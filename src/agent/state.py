"""LangGraph state definitions."""

from typing import Annotated, Sequence
from typing_extensions import TypedDict
from langgraph.graph import add_messages

from src.models.conversation_models import ConversationMode, JiraContext, BRSContext


class AgentState(TypedDict):
    """State for the Jira & BRS agent."""
    
    # Conversation tracking
    messages: Annotated[Sequence, add_messages]
    conversation_id: str
    user_id: str
    session_id: str
    
    # Mode and context
    mode: ConversationMode
    jira_context: JiraContext | None
    brs_context: BRSContext | None
    
    # Current step tracking
    current_step: str
    next_action: str
    
    # Temporary storage
    last_validation_result: dict | None
    pending_confirmation: bool
