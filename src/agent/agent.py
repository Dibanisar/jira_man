"""Main agent class for Jira & BRS Client Assistant."""

import uuid
from typing import Optional
from langchain_core.messages import HumanMessage

from src.models.conversation_models import ConversationMode
from .graph import create_agent_graph
from .state import AgentState


class JiraBRSAgent:
    """Main agent for handling Jira ticket creation and BRS completion."""
    
    def __init__(self, user_id: str = "anonymous"):
        """
        Initialize the agent.
        
        Args:
            user_id: User identifier for audit logging
        """
        self.user_id = user_id
        self.graph = create_agent_graph()
        self.conversation_id = str(uuid.uuid4())
        self.session_id = str(uuid.uuid4())
    
    async def process_message(self, message: str) -> str:
        """
        Process a user message and return the agent's response.
        
        Args:
            message: User's message
        
        Returns:
            Agent's response
        """
        # Create initial state if this is the first message
        config = {"configurable": {"thread_id": self.conversation_id}}
        
        # Get current state or create new one
        try:
            current_state = await self.graph.aget_state(config)
            state = current_state.values if current_state else self._create_initial_state()
        except:
            state = self._create_initial_state()
        
        # Add user message
        state["messages"].append(HumanMessage(content=message))
        
        # Run graph
        result = await self.graph.ainvoke(state, config)
        
        # Extract last assistant message
        assistant_messages = [
            msg for msg in result["messages"]
            if hasattr(msg, "type") and msg.type == "ai"
        ]
        
        if assistant_messages:
            return assistant_messages[-1].content
        
        return "I'm not sure how to help with that. Could you please rephrase?"
    
    def _create_initial_state(self) -> AgentState:
        """Create initial agent state."""
        return {
            "messages": [],
            "conversation_id": self.conversation_id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "mode": ConversationMode.INITIAL,
            "jira_context": None,
            "brs_context": None,
            "current_step": "initial",
            "next_action": "determine_mode",
            "last_validation_result": None,
            "pending_confirmation": False,
        }
    
    def reset(self):
        """Reset the conversation."""
        self.conversation_id = str(uuid.uuid4())
        self.session_id = str(uuid.uuid4())
