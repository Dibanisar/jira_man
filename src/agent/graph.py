"""LangGraph workflow definition."""

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from .state import AgentState
from .nodes import (
    determine_mode,
    jira_collect_fields,
    jira_validate_fields,
    jira_confirm_ticket,
    jira_create_ticket,
    brs_guide_section,
    provide_info,
)


def create_agent_graph():
    """Create the LangGraph workflow for the Jira & BRS assistant."""
    
    # Create graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("determine_mode", determine_mode)
    workflow.add_node("jira_collect", jira_collect_fields)
    workflow.add_node("jira_validate", jira_validate_fields)
    workflow.add_node("jira_confirm", jira_confirm_ticket)
    workflow.add_node("jira_create", jira_create_ticket)
    workflow.add_node("brs_guide", brs_guide_section)
    workflow.add_node("provide_info", provide_info)
    
    # Set entry point
    workflow.set_entry_point("determine_mode")
    
    # Add conditional edges from determine_mode
    def route_from_mode(state: AgentState) -> str:
        return state["next_action"]
    
    workflow.add_conditional_edges(
        "determine_mode",
        route_from_mode,
        {
            "jira_collect": "jira_collect",
            "brs_guide": "brs_guide",
            "provide_info": "provide_info",
        }
    )
    
    # Jira workflow edges
    workflow.add_conditional_edges(
        "jira_collect",
        route_from_mode,
        {
            "jira_validate": "jira_validate",
            "wait_for_user": END,
        }
    )
    
    workflow.add_conditional_edges(
        "jira_validate",
        route_from_mode,
        {
            "jira_confirm": "jira_confirm",
            "jira_show_errors": "jira_collect",
            "error": END,
        }
    )
    
    workflow.add_conditional_edges(
        "jira_confirm",
        route_from_mode,
        {
            "jira_create": "jira_create",
            "wait_for_user": END,
        }
    )
    
    workflow.add_conditional_edges(
        "jira_create",
        route_from_mode,
        {
            "complete": END,
            "error": END,
        }
    )
    
    # BRS workflow edges
    workflow.add_conditional_edges(
        "brs_guide",
        route_from_mode,
        {
            "wait_for_user": END,
            "brs_export": END,
        }
    )
    
    # Info mode edge
    workflow.add_edge("provide_info", END)
    
    # Compile graph with memory
    memory = MemorySaver()
    return workflow.compile(checkpointer=memory)
