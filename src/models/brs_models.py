"""BRS (Business Requirements Specification) data models."""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class BRSStatus(str, Enum):
    """BRS document status."""
    DRAFT = "draft"
    COMPLETE = "complete"
    EXPORTED = "exported"


class BRSSection(BaseModel):
    """Individual BRS section."""
    title: str
    content: str = ""
    questions: list[str] = Field(default_factory=list)
    completed: bool = False
    last_modified: datetime = Field(default_factory=datetime.now, alias="lastModified")
    word_count: int = Field(default=0, alias="wordCount")

    def update_word_count(self) -> None:
        """Update the word count based on content."""
        self.word_count = len(self.content.split())


class BRSSections(BaseModel):
    """All BRS sections."""
    business_overview: BRSSection = Field(
        default_factory=lambda: BRSSection(title="Business Overview"),
        alias="businessOverview"
    )
    problem_statement: BRSSection = Field(
        default_factory=lambda: BRSSection(title="Problem Statement"),
        alias="problemStatement"
    )
    objectives_and_success_criteria: BRSSection = Field(
        default_factory=lambda: BRSSection(title="Objectives and Success Criteria"),
        alias="objectivesAndSuccessCriteria"
    )
    scope_definition: BRSSection = Field(
        default_factory=lambda: BRSSection(title="Scope Definition (In-Scope and Out-of-Scope)"),
        alias="scopeDefinition"
    )
    functional_requirements: BRSSection = Field(
        default_factory=lambda: BRSSection(title="Functional Requirements"),
        alias="functionalRequirements"
    )
    non_functional_requirements: BRSSection = Field(
        default_factory=lambda: BRSSection(title="Non-Functional Requirements"),
        alias="nonFunctionalRequirements"
    )
    assumptions_and_constraints: BRSSection = Field(
        default_factory=lambda: BRSSection(title="Assumptions and Constraints"),
        alias="assumptionsAndConstraints"
    )
    dependencies_and_risks: BRSSection = Field(
        default_factory=lambda: BRSSection(title="Dependencies and Risks"),
        alias="dependenciesAndRisks"
    )
    acceptance_criteria: BRSSection = Field(
        default_factory=lambda: BRSSection(title="Acceptance Criteria"),
        alias="acceptanceCriteria"
    )
    sign_off: BRSSection = Field(
        default_factory=lambda: BRSSection(title="Sign-off"),
        alias="signOff"
    )

    def get_section_order(self) -> list[str]:
        """Return the ordered list of section field names."""
        return [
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

    def get_section_by_name(self, name: str) -> Optional[BRSSection]:
        """Get a section by its field name."""
        return getattr(self, name, None)


class BRSMetadata(BaseModel):
    """BRS document metadata."""
    draft_id: str = Field(alias="draftId")
    title: str
    created_by: str = Field(alias="createdBy")
    created_at: datetime = Field(default_factory=datetime.now, alias="createdAt")
    last_modified: datetime = Field(default_factory=datetime.now, alias="lastModified")
    version: int = 1
    status: BRSStatus = BRSStatus.DRAFT


class BRSDocument(BaseModel):
    """Complete BRS document."""
    metadata: BRSMetadata
    sections: BRSSections


class SaveBRSDraftInput(BaseModel):
    """Input for saving a BRS draft."""
    client_id: str = Field(alias="clientId")
    sections: dict[str, BRSSection]
    metadata: dict[str, str]


class SaveDraftResult(BaseModel):
    """Result of saving a BRS draft."""
    draft_id: str = Field(alias="draftId")
    saved_at: datetime = Field(default_factory=datetime.now, alias="savedAt")
    version: int


class ExportFormat(str, Enum):
    """BRS export formats."""
    MARKDOWN = "markdown"
    DOCX = "docx"
    PDF = "pdf"


class ExportBRSInput(BaseModel):
    """Input for exporting a BRS document."""
    draft_id: str = Field(alias="draftId")
    format: ExportFormat
    include_metadata: bool = Field(default=True, alias="includeMetadata")


class ExportResult(BaseModel):
    """Result of exporting a BRS document."""
    document_url: str = Field(alias="documentUrl")
    format: ExportFormat
    expires_at: datetime = Field(alias="expiresAt")
    file_size: int = Field(alias="fileSize")


class SharePointLinkResult(BaseModel):
    """Result of getting SharePoint BRS template link."""
    url: str
    template_name: str = Field(alias="templateName")
    description: str
    last_modified: datetime = Field(alias="lastModified")


class GetSharePointLinkInput(BaseModel):
    """Input for getting SharePoint link."""
    template_type: Optional[str] = Field(None, alias="templateType")
