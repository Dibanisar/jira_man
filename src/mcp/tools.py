"""MCP tool implementations."""

import uuid
from datetime import datetime
from typing import Any

from src.models.jira_models import (
    CreateJiraTicketInput,
    GetJiraMetadataInput,
    ValidateJiraFieldsInput,
)
from src.models.brs_models import (
    GetSharePointLinkInput,
    SaveBRSDraftInput,
    ExportBRSInput,
    BRSDocument,
    BRSMetadata,
    BRSSections,
    BRSStatus,
)
from src.models.mcp_models import MCPToolResponse
from src.validation.validators import JiraFieldValidator
from src.utils.error_handling import ErrorSanitizer
from src.utils.audit_logger import AuditLogger, EventType

from .jira_client import JiraClient
from .sharepoint_client import SharePointClient
from .storage import DocumentStorage


# Initialize clients
jira_client = JiraClient()
sharepoint_client = SharePointClient()
storage = DocumentStorage()
audit_logger = AuditLogger()


def create_jira_ticket(
    ticket_data: dict[str, Any],
    user_id: str = "anonymous",
    session_id: str = "default"
) -> MCPToolResponse:
    """
    Create a Jira ticket.
    
    Args:
        ticket_data: Ticket information
        user_id: User identifier for audit logging
        session_id: Session identifier for audit logging
    
    Returns:
        MCP response with ticket result or error
    """
    request_id = str(uuid.uuid4())
    
    try:
        # Parse and validate input
        ticket_input = CreateJiraTicketInput(**ticket_data)
        
        # Create ticket
        result = jira_client.create_ticket(ticket_input)
        
        # Log audit event
        audit_logger.log_ticket_created(
            user_id=user_id,
            session_id=session_id,
            ticket_key=result.ticket_key,
            issue_type=ticket_input.issue_type.value,
            priority=ticket_input.priority.value,
            project_key=jira_client.project_key,
        )
        
        return MCPToolResponse.success_response(
            data=result.model_dump(by_alias=True),
            request_id=request_id
        )
    
    except Exception as e:
        sanitized_message = ErrorSanitizer.sanitize_error_message(e)
        user_message = ErrorSanitizer.get_user_friendly_message(e, "creating ticket")
        
        return MCPToolResponse.error_response(
            code="TICKET_CREATION_FAILED",
            message=sanitized_message,
            user_message=user_message,
            request_id=request_id,
            retryable=ErrorSanitizer.should_retry(e)
        )


def get_jira_metadata(
    project_key: str = None,
    user_id: str = "anonymous",
    session_id: str = "default"
) -> MCPToolResponse:
    """
    Get Jira project metadata.
    
    Args:
        project_key: Project key (optional)
        user_id: User identifier
        session_id: Session identifier
    
    Returns:
        MCP response with metadata or error
    """
    request_id = str(uuid.uuid4())
    
    try:
        metadata = jira_client.get_metadata(project_key)
        
        return MCPToolResponse.success_response(
            data=metadata.model_dump(by_alias=True),
            request_id=request_id
        )
    
    except Exception as e:
        sanitized_message = ErrorSanitizer.sanitize_error_message(e)
        user_message = ErrorSanitizer.get_user_friendly_message(e, "fetching metadata")
        
        return MCPToolResponse.error_response(
            code="METADATA_FETCH_FAILED",
            message=sanitized_message,
            user_message=user_message,
            request_id=request_id,
            retryable=ErrorSanitizer.should_retry(e)
        )


def validate_jira_fields(
    fields: dict[str, Any],
    project_key: str = None,
    user_id: str = "anonymous",
    session_id: str = "default"
) -> MCPToolResponse:
    """
    Validate Jira ticket fields.
    
    Args:
        fields: Fields to validate
        project_key: Project key (optional)
        user_id: User identifier
        session_id: Session identifier
    
    Returns:
        MCP response with validation result
    """
    request_id = str(uuid.uuid4())
    
    try:
        validation_result = JiraFieldValidator.validate_all(fields)
        
        return MCPToolResponse.success_response(
            data=validation_result.model_dump(),
            request_id=request_id
        )
    
    except Exception as e:
        sanitized_message = ErrorSanitizer.sanitize_error_message(e)
        user_message = ErrorSanitizer.get_user_friendly_message(e, "validating fields")
        
        return MCPToolResponse.error_response(
            code="VALIDATION_FAILED",
            message=sanitized_message,
            user_message=user_message,
            request_id=request_id,
            retryable=False
        )


def get_sharepoint_brs_link(
    template_type: str = None,
    user_id: str = "anonymous",
    session_id: str = "default"
) -> MCPToolResponse:
    """
    Get SharePoint BRS template link.
    
    Args:
        template_type: Optional template variant
        user_id: User identifier
        session_id: Session identifier
    
    Returns:
        MCP response with SharePoint link
    """
    request_id = str(uuid.uuid4())
    
    try:
        result = sharepoint_client.get_brs_template_link(template_type)
        
        return MCPToolResponse.success_response(
            data=result.model_dump(by_alias=True),
            request_id=request_id
        )
    
    except Exception as e:
        sanitized_message = ErrorSanitizer.sanitize_error_message(e)
        user_message = ErrorSanitizer.get_user_friendly_message(e, "fetching template link")
        
        return MCPToolResponse.error_response(
            code="TEMPLATE_LINK_FAILED",
            message=sanitized_message,
            user_message=user_message,
            request_id=request_id,
            retryable=False
        )


def save_brs_draft(
    draft_data: dict[str, Any],
    user_id: str = "anonymous",
    session_id: str = "default"
) -> MCPToolResponse:
    """
    Save a BRS draft.
    
    Args:
        draft_data: Draft data including sections and metadata
        user_id: User identifier
        session_id: Session identifier
    
    Returns:
        MCP response with save result
    """
    request_id = str(uuid.uuid4())
    
    try:
        # Create BRS document from draft data
        draft_id = draft_data.get("draft_id") or str(uuid.uuid4())
        
        metadata = BRSMetadata(
            draft_id=draft_id,
            title=draft_data.get("title", "Untitled BRS"),
            created_by=user_id,
            status=BRSStatus.DRAFT
        )
        
        sections = BRSSections(**draft_data.get("sections", {}))
        document = BRSDocument(metadata=metadata, sections=sections)
        
        # Save draft
        result = storage.save_draft(document)
        
        # Calculate total word count
        total_words = sum(
            section.word_count
            for section in sections.model_dump().values()
            if isinstance(section, dict) and "word_count" in section
        )
        
        # Log audit event
        audit_logger.log_brs_generated(
            user_id=user_id,
            session_id=session_id,
            draft_id=result.draft_id,
            section_count=len(sections.get_section_order()),
            total_word_count=total_words,
        )
        
        return MCPToolResponse.success_response(
            data=result.model_dump(by_alias=True),
            request_id=request_id
        )
    
    except Exception as e:
        sanitized_message = ErrorSanitizer.sanitize_error_message(e)
        user_message = ErrorSanitizer.get_user_friendly_message(e, "saving draft")
        
        return MCPToolResponse.error_response(
            code="DRAFT_SAVE_FAILED",
            message=sanitized_message,
            user_message=user_message,
            request_id=request_id,
            retryable=True
        )


def export_brs_document(
    export_data: dict[str, Any],
    user_id: str = "anonymous",
    session_id: str = "default"
) -> MCPToolResponse:
    """
    Export a BRS document.
    
    Args:
        export_data: Export parameters including draft_id and format
        user_id: User identifier
        session_id: Session identifier
    
    Returns:
        MCP response with export result
    """
    request_id = str(uuid.uuid4())
    
    try:
        export_input = ExportBRSInput(**export_data)
        
        result = storage.export_document(
            draft_id=export_input.draft_id,
            format=export_input.format,
            include_metadata=export_input.include_metadata
        )
        
        # Log audit event
        audit_logger.log_brs_exported(
            user_id=user_id,
            session_id=session_id,
            draft_id=export_input.draft_id,
            format=export_input.format.value,
            file_size=result.file_size,
        )
        
        return MCPToolResponse.success_response(
            data=result.model_dump(by_alias=True),
            request_id=request_id
        )
    
    except Exception as e:
        sanitized_message = ErrorSanitizer.sanitize_error_message(e)
        user_message = ErrorSanitizer.get_user_friendly_message(e, "exporting document")
        
        return MCPToolResponse.error_response(
            code="EXPORT_FAILED",
            message=sanitized_message,
            user_message=user_message,
            request_id=request_id,
            retryable=True
        )
