"""Integration tests for end-to-end workflows."""

import pytest
from unittest.mock import Mock, patch

from src.agent import JiraBRSAgent
from src.models.jira_models import JiraTicketResult


@pytest.mark.asyncio
class TestJiraTicketCreationFlow:
    """Integration tests for Jira ticket creation workflow."""
    
    @patch("src.mcp.jira_client.JiraClient.create_ticket")
    async def test_complete_ticket_creation_workflow(self, mock_create_ticket):
        """Test the complete ticket creation workflow from start to finish."""
        
        # Mock successful ticket creation
        mock_create_ticket.return_value = JiraTicketResult(
            ticket_key="PROJ-123",
            summary="Test ticket",
            status="Open",
            link="https://jira.example.com/browse/PROJ-123",
            created_at="2024-01-01T00:00:00Z"
        )
        
        agent = JiraBRSAgent(user_id="test_user")
        
        # User initiates ticket creation
        response1 = await agent.process_message("I need to log a bug")
        assert "ticket" in response1.lower() or "bug" in response1.lower()
        
        # Provide summary
        response2 = await agent.process_message("Login page is broken")
        assert "description" in response2.lower() or "detail" in response2.lower()
        
        # Provide description
        response3 = await agent.process_message(
            "Users cannot log in with valid credentials. "
            "The login button doesn't respond when clicked."
        )
        assert "priority" in response3.lower() or "type" in response3.lower()
        
        # Provide priority
        response4 = await agent.process_message("High")
        # Should ask for issue type or confirm
        
        # Provide issue type
        response5 = await agent.process_message("Bug")
        # Should show summary and ask for confirmation
        
        # Confirm creation
        response6 = await agent.process_message("Yes, create it")
        assert "PROJ-123" in response6 or "created" in response6.lower()


@pytest.mark.asyncio
class TestBRSCompletionFlow:
    """Integration tests for BRS completion workflow."""
    
    async def test_brs_section_guidance(self):
        """Test BRS section-by-section guidance."""
        
        agent = JiraBRSAgent(user_id="test_user")
        
        # User requests BRS help
        response = await agent.process_message("I need help with a BRS document")
        
        assert "brs" in response.lower() or "requirements" in response.lower()


@pytest.mark.asyncio
class TestErrorHandling:
    """Integration tests for error handling."""
    
    @patch("src.mcp.jira_client.JiraClient.create_ticket")
    async def test_handles_api_errors_gracefully(self, mock_create_ticket):
        """Test that API errors are handled gracefully."""
        
        # Mock API error
        mock_create_ticket.side_effect = Exception("Connection timeout")
        
        agent = JiraBRSAgent(user_id="test_user")
        
        # This should not crash the agent
        response = await agent.process_message("Create a ticket")
        
        # Should get some response, not an exception
        assert isinstance(response, str)
        assert len(response) > 0
