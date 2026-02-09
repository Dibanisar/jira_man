"""Jira API client with authentication and error handling."""

import os
from typing import Optional
from jira import JIRA
from jira.exceptions import JIRAError

from src.models.jira_models import (
    CreateJiraTicketInput,
    JiraTicketResult,
    JiraMetadata,
)
from src.utils.error_handling import ErrorSanitizer
from src.utils.retry import with_retry, RetryConfig


class JiraClient:
    """Client for interacting with Jira API."""
    
    def __init__(self):
        """Initialize Jira client with credentials from environment."""
        self.jira_url = os.getenv("JIRA_URL")
        self.jira_email = os.getenv("JIRA_EMAIL")
        self.jira_token = os.getenv("JIRA_API_TOKEN")
        self.project_key = os.getenv("JIRA_PROJECT_KEY", "PROJ")
        
        if not all([self.jira_url, self.jira_email, self.jira_token]):
            raise ValueError(
                "Missing required Jira credentials. "
                "Please set JIRA_URL, JIRA_EMAIL, and JIRA_API_TOKEN environment variables."
            )
        
        self.client = JIRA(
            server=self.jira_url,
            basic_auth=(self.jira_email, self.jira_token)
        )
    
    @with_retry(RetryConfig(max_retries=3, base_delay=1.0))
    def create_ticket(self, ticket_data: CreateJiraTicketInput) -> JiraTicketResult:
        """
        Create a Jira ticket.
        
        Args:
            ticket_data: Ticket information
        
        Returns:
            Created ticket result
        
        Raises:
            JIRAError: If ticket creation fails
        """
        try:
            issue_dict = {
                "project": {"key": self.project_key},
                "summary": ticket_data.summary,
                "description": ticket_data.description,
                "issuetype": {"name": ticket_data.issue_type.value},
                "priority": {"name": ticket_data.priority.value},
            }
            
            # Add components if provided
            if ticket_data.components:
                issue_dict["components"] = [{"name": c} for c in ticket_data.components]
            
            # Add labels if provided
            if ticket_data.labels:
                issue_dict["labels"] = ticket_data.labels
            
            issue = self.client.create_issue(fields=issue_dict)
            
            # Add attachments if provided
            if ticket_data.attachment_urls:
                for url in ticket_data.attachment_urls:
                    # Note: This would need actual file handling in production
                    pass
            
            return JiraTicketResult(
                ticket_key=issue.key,
                summary=issue.fields.summary,
                status=issue.fields.status.name,
                link=f"{self.jira_url}/browse/{issue.key}",
                created_at=issue.fields.created,
            )
        
        except JIRAError as e:
            # Check if it's a rate limit error
            if e.status_code == 429:
                raise Exception("RateLimitError: Too many requests")
            raise e
    
    def get_metadata(self, project_key: Optional[str] = None) -> JiraMetadata:
        """
        Get Jira project metadata.
        
        Args:
            project_key: Project key (uses default if not provided)
        
        Returns:
            Project metadata including issue types, priorities, components
        """
        project_key = project_key or self.project_key
        
        try:
            # Get project
            project = self.client.project(project_key)
            
            # Get issue types
            issue_types = [
                {"name": it.name, "description": it.description or ""}
                for it in self.client.issue_types()
            ]
            
            # Get priorities
            priorities = [
                {"name": p.name, "description": p.description or ""}
                for p in self.client.priorities()
            ]
            
            # Get components
            components = [
                {"name": c.name, "description": c.description or ""}
                for c in self.client.project_components(project)
            ]
            
            return JiraMetadata(
                issue_types=issue_types,
                priorities=priorities,
                components=components,
            )
        
        except JIRAError as e:
            raise Exception(f"Failed to get Jira metadata: {ErrorSanitizer.sanitize_error_message(e)}")
