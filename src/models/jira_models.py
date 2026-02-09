"""Jira-related data models."""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class IssueType(str, Enum):
    """Jira issue types."""
    BUG = "Bug"
    TASK = "Task"
    STORY = "Story"
    EPIC = "Epic"
    SUBTASK = "Subtask"


class Priority(str, Enum):
    """Jira priority levels."""
    HIGHEST = "Highest"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
    LOWEST = "Lowest"


class Attachment(BaseModel):
    """File attachment model."""
    filename: str
    url: str
    mime_type: str = Field(alias="mimeType")
    size: int


class CreateJiraTicketInput(BaseModel):
    """Input model for creating a Jira ticket."""
    summary: str = Field(..., min_length=10, max_length=255)
    description: str = Field(..., min_length=1)
    issue_type: IssueType = Field(alias="issueType")
    priority: Priority
    components: list[str] = Field(default_factory=list)
    labels: list[str] = Field(default_factory=list)
    attachment_urls: list[str] = Field(default_factory=list, alias="attachmentUrls")

    @field_validator("summary")
    @classmethod
    def validate_summary(cls, v: str) -> str:
        """Validate summary is not just whitespace."""
        if not v.strip():
            raise ValueError("Summary cannot be empty or whitespace only")
        return v.strip()

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str) -> str:
        """Validate description is not just whitespace."""
        if not v.strip():
            raise ValueError("Description cannot be empty or whitespace only")
        return v.strip()


class JiraTicketResult(BaseModel):
    """Result model for a created Jira ticket."""
    ticket_key: str = Field(alias="ticketKey")
    summary: str
    status: str
    link: str
    created_at: datetime = Field(alias="createdAt")


class JiraTicket(BaseModel):
    """Complete Jira ticket model."""
    summary: str
    description: str
    issue_type: IssueType = Field(alias="issueType")
    priority: Priority
    components: list[str] = Field(default_factory=list)
    labels: list[str] = Field(default_factory=list)
    attachments: list[Attachment] = Field(default_factory=list)
    
    # System fields (populated after creation)
    ticket_key: Optional[str] = Field(None, alias="ticketKey")
    status: Optional[str] = None
    created_at: Optional[datetime] = Field(None, alias="createdAt")
    created_by: Optional[str] = Field(None, alias="createdBy")
    link: Optional[str] = None


class JiraMetadata(BaseModel):
    """Jira project metadata."""
    issue_types: list[dict[str, str]] = Field(alias="issueTypes")
    priorities: list[dict[str, str]]
    components: list[dict[str, str]]
    custom_fields: dict = Field(default_factory=dict, alias="customFields")


class GetJiraMetadataInput(BaseModel):
    """Input for getting Jira metadata."""
    project_key: str = Field(alias="projectKey")
    fields: Optional[list[str]] = None


class ValidateJiraFieldsInput(BaseModel):
    """Input for validating Jira fields."""
    fields: CreateJiraTicketInput
    project_key: str = Field(alias="projectKey")


class ValidationError(BaseModel):
    """Single validation error."""
    field: str
    message: str
    suggestion: Optional[str] = None


class ValidationResult(BaseModel):
    """Result of field validation."""
    valid: bool
    errors: list[ValidationError] = Field(default_factory=list)
