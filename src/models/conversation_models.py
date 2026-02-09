"""Conversation state and context models."""

from datetime import datetime
from enum import Enum
from typing import Optional, Union
from pydantic import BaseModel, Field

from .jira_models import CreateJiraTicketInput, ValidationResult
from .brs_models import BRSSection


class ConversationMode(str, Enum):
    """Conversation mode types."""
    INITIAL = "initial"
    JIRA = "jira"
    BRS = "brs"
    INFO = "info"


class JiraStep(str, Enum):
    """Steps in Jira ticket creation workflow."""
    COLLECTING = "collecting"
    VALIDATING = "validating"
    CONFIRMING = "confirming"
    CREATING = "creating"


class BRSWorkflow(str, Enum):
    """BRS completion workflow types."""
    GUIDED = "guided"
    TEMPLATE = "template"


class ConversationMessage(BaseModel):
    """Single conversation message."""
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)


class JiraContext(BaseModel):
    """Context for Jira ticket creation."""
    collected_fields: dict = Field(default_factory=dict, alias="collectedFields")
    validation_errors: Optional[ValidationResult] = Field(None, alias="validationErrors")
    current_step: JiraStep = Field(default=JiraStep.COLLECTING, alias="currentStep")
    
    def has_field(self, field: str) -> bool:
        """Check if a field has been collected."""
        return field in self.collected_fields and self.collected_fields[field] is not None
    
    def set_field(self, field: str, value: any) -> None:
        """Set a field value."""
        self.collected_fields[field] = value
    
    def get_field(self, field: str) -> any:
        """Get a field value."""
        return self.collected_fields.get(field)
    
    def is_complete(self) -> bool:
        """Check if all required fields are collected."""
        required = ["summary", "description", "issue_type", "priority"]
        return all(self.has_field(f) for f in required)


class BRSContext(BaseModel):
    """Context for BRS completion."""
    draft_id: Optional[str] = Field(None, alias="draftId")
    current_section: Optional[str] = Field(None, alias="currentSection")
    completed_sections: list[str] = Field(default_factory=list, alias="completedSections")
    sections: dict[str, BRSSection] = Field(default_factory=dict)
    workflow: BRSWorkflow = BRSWorkflow.GUIDED
    
    def mark_section_complete(self, section_name: str) -> None:
        """Mark a section as completed."""
        if section_name not in self.completed_sections:
            self.completed_sections.append(section_name)
    
    def is_section_complete(self, section_name: str) -> bool:
        """Check if a section is completed."""
        return section_name in self.completed_sections
    
    def get_next_section(self) -> Optional[str]:
        """Get the next incomplete section."""
        section_order = [
            "business_overview",
            "problem_statement",
            "objectives_and_success_criteria",
            "scope_definition",
            "functional_requirements",
            "non_functional_requirements",
            "assumptions_and_constraints",
            "dependencies_and_risks",
            "acceptance_criteria",
            "sign_off",
        ]
        
        for section in section_order:
            if not self.is_section_complete(section):
                return section
        return None
    
    def all_sections_complete(self) -> bool:
        """Check if all sections are completed."""
        return self.get_next_section() is None


class ConversationState(BaseModel):
    """Overall conversation state."""
    conversation_id: str = Field(alias="conversationId")
    mode: ConversationMode = ConversationMode.INITIAL
    context: Optional[Union[JiraContext, BRSContext]] = None
    history: list[ConversationMessage] = Field(default_factory=list)
    
    def add_message(self, role: str, content: str) -> None:
        """Add a message to the conversation history."""
        self.history.append(ConversationMessage(role=role, content=content))
    
    def get_jira_context(self) -> Optional[JiraContext]:
        """Get Jira context if in Jira mode."""
        if self.mode == ConversationMode.JIRA and isinstance(self.context, JiraContext):
            return self.context
        return None
    
    def get_brs_context(self) -> Optional[BRSContext]:
        """Get BRS context if in BRS mode."""
        if self.mode == ConversationMode.BRS and isinstance(self.context, BRSContext):
            return self.context
        return None
