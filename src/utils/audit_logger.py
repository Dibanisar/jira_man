"""Audit logging for compliance and tracking."""

import json
import os
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Optional
from pydantic import BaseModel, Field


class EventType(str, Enum):
    """Types of auditable events."""
    TICKET_CREATED = "ticket_created"
    BRS_GENERATED = "brs_generated"
    BRS_EXPORTED = "brs_exported"
    VALIDATION_FAILED = "validation_failed"
    API_ERROR = "api_error"


class AuditLogEntry(BaseModel):
    """Single audit log entry."""
    event_id: str = Field(alias="eventId")
    timestamp: datetime = Field(default_factory=datetime.now)
    event_type: EventType = Field(alias="eventType")
    user_id: str = Field(alias="userId")
    session_id: str = Field(alias="sessionId")
    details: dict[str, Any]
    ip_address: Optional[str] = Field(None, alias="ipAddress")
    user_agent: Optional[str] = Field(None, alias="userAgent")
    duration: Optional[int] = None  # milliseconds


class AuditLogger:
    """Logger for audit events."""
    
    def __init__(self, log_path: str = "./logs/audit.jsonl"):
        """
        Initialize audit logger.
        
        Args:
            log_path: Path to the audit log file
        """
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
    
    def log_event(
        self,
        event_type: EventType,
        user_id: str,
        session_id: str,
        details: dict[str, Any],
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        duration: Optional[int] = None,
    ) -> None:
        """
        Log an audit event.
        
        Args:
            event_type: Type of event
            user_id: User identifier
            session_id: Session identifier
            details: Event-specific details
            ip_address: Optional IP address
            user_agent: Optional user agent string
            duration: Optional duration in milliseconds
        """
        import uuid
        
        # Sanitize details to ensure no credentials are logged
        sanitized_details = self._sanitize_details(details)
        
        entry = AuditLogEntry(
            event_id=str(uuid.uuid4()),
            event_type=event_type,
            user_id=user_id,
            session_id=session_id,
            details=sanitized_details,
            ip_address=ip_address,
            user_agent=user_agent,
            duration=duration,
        )
        
        # Write to log file (append mode)
        with open(self.log_path, "a") as f:
            f.write(entry.model_dump_json(by_alias=True) + "\n")
    
    def _sanitize_details(self, details: dict[str, Any]) -> dict[str, Any]:
        """Remove sensitive information from details."""
        import re
        
        sanitized = {}
        sensitive_keys = [
            "password", "token", "api_key", "secret", "credential",
            "authorization", "auth", "bearer"
        ]
        
        for key, value in details.items():
            # Check if key contains sensitive terms
            if any(term in key.lower() for term in sensitive_keys):
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, str):
                # Sanitize string values
                sanitized_value = value
                sanitized_value = re.sub(
                    r'token[=:]\s*\S+',
                    'token=[REDACTED]',
                    sanitized_value,
                    flags=re.IGNORECASE
                )
                sanitized_value = re.sub(
                    r'password[=:]\s*\S+',
                    'password=[REDACTED]',
                    sanitized_value,
                    flags=re.IGNORECASE
                )
                sanitized[key] = sanitized_value
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_details(value)
            else:
                sanitized[key] = value
        
        return sanitized
    
    def log_ticket_created(
        self,
        user_id: str,
        session_id: str,
        ticket_key: str,
        issue_type: str,
        priority: str,
        project_key: str,
    ) -> None:
        """Log a ticket creation event."""
        self.log_event(
            event_type=EventType.TICKET_CREATED,
            user_id=user_id,
            session_id=session_id,
            details={
                "ticket_key": ticket_key,
                "issue_type": issue_type,
                "priority": priority,
                "project_key": project_key,
            }
        )
    
    def log_brs_generated(
        self,
        user_id: str,
        session_id: str,
        draft_id: str,
        section_count: int,
        total_word_count: int,
    ) -> None:
        """Log a BRS generation event."""
        self.log_event(
            event_type=EventType.BRS_GENERATED,
            user_id=user_id,
            session_id=session_id,
            details={
                "draft_id": draft_id,
                "section_count": section_count,
                "total_word_count": total_word_count,
            }
        )
    
    def log_brs_exported(
        self,
        user_id: str,
        session_id: str,
        draft_id: str,
        format: str,
        file_size: int,
    ) -> None:
        """Log a BRS export event."""
        self.log_event(
            event_type=EventType.BRS_EXPORTED,
            user_id=user_id,
            session_id=session_id,
            details={
                "draft_id": draft_id,
                "format": format,
                "file_size": file_size,
            }
        )
