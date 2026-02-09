"""LangGraph node implementations."""

from typing import Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from src.models.conversation_models import ConversationMode, JiraContext, BRSContext, JiraStep
from src.mcp.tools import (
    validate_jira_fields,
    create_jira_ticket,
    get_sharepoint_brs_link,
    save_brs_draft,
)
from .prompts import (
    SYSTEM_PROMPT,
    JIRA_MODE_PROMPT,
    BRS_MODE_PROMPT,
    JIRA_FIELD_EXPLANATIONS,
    BRS_SECTION_GUIDANCE,
)
from .state import AgentState


# Initialize LLM
llm = ChatOpenAI(model="gpt-4", temperature=0.7)


def determine_mode(state: AgentState) -> AgentState:
    """Determine which mode the user needs based on their message."""
    
    last_message = state["messages"][-1].content.lower()
    
    # Check for Jira-related keywords
    jira_keywords = ["ticket", "bug", "issue", "task", "jira", "report", "problem"]
    brs_keywords = ["brs", "requirements", "specification", "document", "documentation"]
    
    if any(keyword in last_message for keyword in jira_keywords):
        state["mode"] = ConversationMode.JIRA
        state["jira_context"] = JiraContext()
        state["next_action"] = "jira_collect"
    elif any(keyword in last_message for keyword in brs_keywords):
        state["mode"] = ConversationMode.BRS
        state["brs_context"] = BRSContext()
        state["next_action"] = "brs_guide"
    else:
        state["mode"] = ConversationMode.INFO
        state["next_action"] = "provide_info"
    
    return state


def jira_collect_fields(state: AgentState) -> AgentState:
    """Collect Jira ticket fields from the user."""
    
    jira_ctx = state["jira_context"]
    if not jira_ctx:
        jira_ctx = JiraContext()
        state["jira_context"] = jira_ctx
    
    # Determine which field to collect next
    required_fields = ["summary", "description", "issue_type", "priority"]
    
    for field in required_fields:
        if not jira_ctx.has_field(field):
            # Ask for this field
            prompt = _build_field_collection_prompt(field, state)
            response = llm.invoke(prompt)
            
            state["messages"].append(AIMessage(content=response.content))
            state["current_step"] = f"collecting_{field}"
            state["next_action"] = "wait_for_user"
            return state
    
    # All fields collected, move to validation
    state["next_action"] = "jira_validate"
    return state


def _build_field_collection_prompt(field: str, state: AgentState) -> list:
    """Build prompt for collecting a specific field."""
    
    messages = [
        SystemMessage(content=SYSTEM_PROMPT + "\n\n" + JIRA_MODE_PROMPT),
    ]
    
    # Add conversation history
    messages.extend(state["messages"])
    
    # Add field-specific guidance
    field_explanation = JIRA_FIELD_EXPLANATIONS.get(field, "")
    messages.append(SystemMessage(
        content=f"Now ask the user for the {field}. Explanation: {field_explanation}"
    ))
    
    return messages


def jira_validate_fields(state: AgentState) -> AgentState:
    """Validate collected Jira fields."""
    
    jira_ctx = state["jira_context"]
    if not jira_ctx:
        state["next_action"] = "error"
        return state
    
    # Call validation tool
    result = validate_jira_fields(
        fields=jira_ctx.collected_fields,
        user_id=state["user_id"],
        session_id=state["session_id"]
    )
    
    if result.success and result.data.get("valid"):
        # Validation passed
        jira_ctx.current_step = JiraStep.CONFIRMING
        state["next_action"] = "jira_confirm"
    else:
        # Validation failed
        jira_ctx.validation_errors = result.data
        state["next_action"] = "jira_show_errors"
    
    state["last_validation_result"] = result.data
    return state


def jira_confirm_ticket(state: AgentState) -> AgentState:
    """Show ticket summary and ask for confirmation."""
    
    jira_ctx = state["jira_context"]
    if not jira_ctx:
        state["next_action"] = "error"
        return state
    
    # Build confirmation message
    summary_parts = [
        "Great! Here's a summary of your ticket:",
        f"\n**Summary:** {jira_ctx.get_field('summary')}",
        f"**Description:** {jira_ctx.get_field('description')}",
        f"**Type:** {jira_ctx.get_field('issue_type')}",
        f"**Priority:** {jira_ctx.get_field('priority')}",
    ]
    
    if jira_ctx.has_field("components"):
        summary_parts.append(f"**Components:** {', '.join(jira_ctx.get_field('components'))}")
    
    if jira_ctx.has_field("labels"):
        summary_parts.append(f"**Labels:** {', '.join(jira_ctx.get_field('labels'))}")
    
    summary_parts.append("\nWould you like me to create this ticket? (Yes/No)")
    
    confirmation_message = "\n".join(summary_parts)
    state["messages"].append(AIMessage(content=confirmation_message))
    state["pending_confirmation"] = True
    state["next_action"] = "wait_for_user"
    
    return state


def jira_create_ticket(state: AgentState) -> AgentState:
    """Create the Jira ticket."""
    
    jira_ctx = state["jira_context"]
    if not jira_ctx:
        state["next_action"] = "error"
        return state
    
    # Call create ticket tool
    result = create_jira_ticket(
        ticket_data=jira_ctx.collected_fields,
        user_id=state["user_id"],
        session_id=state["session_id"]
    )
    
    if result.success:
        ticket_data = result.data
        success_message = (
            f"✅ Ticket created successfully!\n\n"
            f"**Ticket Key:** {ticket_data['ticketKey']}\n"
            f"**Status:** {ticket_data['status']}\n"
            f"**Link:** {ticket_data['link']}\n\n"
            f"Your ticket has been logged and the team will review it soon."
        )
        state["messages"].append(AIMessage(content=success_message))
        state["next_action"] = "complete"
    else:
        error_message = f"I encountered an issue creating your ticket: {result.error.user_message}"
        state["messages"].append(AIMessage(content=error_message))
        state["next_action"] = "error"
    
    return state


def brs_guide_section(state: AgentState) -> AgentState:
    """Guide user through BRS section completion."""
    
    brs_ctx = state["brs_context"]
    if not brs_ctx:
        brs_ctx = BRSContext()
        state["brs_context"] = brs_ctx
    
    # Get next section to complete
    next_section = brs_ctx.get_next_section()
    
    if not next_section:
        # All sections complete
        state["next_action"] = "brs_export"
        return state
    
    # Set current section
    brs_ctx.current_section = next_section
    
    # Get guidance for this section
    guidance = BRS_SECTION_GUIDANCE.get(next_section, "")
    
    # Build prompt
    messages = [
        SystemMessage(content=SYSTEM_PROMPT + "\n\n" + BRS_MODE_PROMPT),
    ]
    messages.extend(state["messages"])
    messages.append(SystemMessage(
        content=f"Guide the user through the {next_section.replace('_', ' ').title()} section. {guidance}"
    ))
    
    response = llm.invoke(messages)
    state["messages"].append(AIMessage(content=response.content))
    state["next_action"] = "wait_for_user"
    
    return state


def provide_info(state: AgentState) -> AgentState:
    """Provide general information or answer questions."""
    
    messages = [SystemMessage(content=SYSTEM_PROMPT)]
    messages.extend(state["messages"])
    
    response = llm.invoke(messages)
    state["messages"].append(AIMessage(content=response.content))
    state["next_action"] = "complete"
    
    return state
