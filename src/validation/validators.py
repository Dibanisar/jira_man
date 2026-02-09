"""Validation engine for Jira fields and BRS content."""

from typing import Any
from src.models.jira_models import (
    CreateJiraTicketInput,
    ValidationResult,
    ValidationError,
    Priority,
    IssueType,
)


class JiraFieldValidator:
    """Validator for Jira ticket fields."""

    REQUIRED_FIELDS = ["summary", "description", "issue_type", "priority"]
    
    @staticmethod
    def validate_required_fields(fields: dict[str, Any]) -> list[ValidationError]:
        """Validate that all required fields are present and non-empty."""
        errors = []
        
        for field in JiraFieldValidator.REQUIRED_FIELDS:
            value = fields.get(field)
            if value is None or (isinstance(value, str) and not value.strip()):
                errors.append(
                    ValidationError(
                        field=field,
                        message=f"{field.replace('_', ' ').title()} is required",
                        suggestion=f"Please provide a {field.replace('_', ' ')}"
                    )
                )
        
        return errors
    
    @staticmethod
    def validate_summary(summary: str) -> list[ValidationError]:
        """Validate summary field."""
        errors = []
        
        if not summary or not summary.strip():
            errors.append(
                ValidationError(
                    field="summary",
                    message="Summary is required",
                    suggestion="Please provide a brief summary of your ticket"
                )
            )
        elif len(summary.strip()) < 10:
            errors.append(
                ValidationError(
                    field="summary",
                    message="Summary is too short",
                    suggestion="Your summary should be at least 10 characters to help others understand your request"
                )
            )
        elif len(summary) > 255:
            errors.append(
                ValidationError(
                    field="summary",
                    message="Summary is too long",
                    suggestion="Please shorten your summary to 255 characters or less"
                )
            )
        
        return errors
    
    @staticmethod
    def validate_description(description: str) -> list[ValidationError]:
        """Validate description field."""
        errors = []
        
        if not description or not description.strip():
            errors.append(
                ValidationError(
                    field="description",
                    message="Description is required",
                    suggestion="Please provide a detailed description of your request"
                )
            )
        elif len(description.strip()) < 20:
            errors.append(
                ValidationError(
                    field="description",
                    message="Description is too brief",
                    suggestion="Please provide more details to help us understand your request better"
                )
            )
        
        return errors
    
    @staticmethod
    def validate_priority(priority: str) -> list[ValidationError]:
        """Validate priority field."""
        errors = []
        
        valid_priorities = [p.value for p in Priority]
        if priority not in valid_priorities:
            errors.append(
                ValidationError(
                    field="priority",
                    message="Invalid priority value",
                    suggestion=f"Please choose from: {', '.join(valid_priorities)}"
                )
            )
        
        return errors
    
    @staticmethod
    def validate_issue_type(issue_type: str) -> list[ValidationError]:
        """Validate issue type field."""
        errors = []
        
        valid_types = [t.value for t in IssueType]
        if issue_type not in valid_types:
            errors.append(
                ValidationError(
                    field="issue_type",
                    message="Invalid issue type",
                    suggestion=f"Please choose from: {', '.join(valid_types)}"
                )
            )
        
        return errors
    
    @staticmethod
    def validate_all(fields: dict[str, Any]) -> ValidationResult:
        """Validate all Jira ticket fields."""
        all_errors = []
        
        # Check required fields first
        all_errors.extend(JiraFieldValidator.validate_required_fields(fields))
        
        # If required fields are missing, return early
        if all_errors:
            return ValidationResult(valid=False, errors=all_errors)
        
        # Validate individual fields
        if "summary" in fields:
            all_errors.extend(JiraFieldValidator.validate_summary(fields["summary"]))
        
        if "description" in fields:
            all_errors.extend(JiraFieldValidator.validate_description(fields["description"]))
        
        if "priority" in fields:
            all_errors.extend(JiraFieldValidator.validate_priority(fields["priority"]))
        
        if "issue_type" in fields:
            all_errors.extend(JiraFieldValidator.validate_issue_type(fields["issue_type"]))
        
        return ValidationResult(
            valid=len(all_errors) == 0,
            errors=all_errors
        )


class BRSContentValidator:
    """Validator for BRS section content."""
    
    MIN_SECTION_WORDS = 10
    
    @staticmethod
    def validate_section_content(content: str, section_name: str) -> ValidationResult:
        """Validate that a BRS section has substantive content."""
        errors = []
        
        if not content or not content.strip():
            errors.append(
                ValidationError(
                    field=section_name,
                    message=f"{section_name.replace('_', ' ').title()} cannot be empty",
                    suggestion="Please provide content for this section"
                )
            )
        else:
            word_count = len(content.split())
            if word_count < BRSContentValidator.MIN_SECTION_WORDS:
                errors.append(
                    ValidationError(
                        field=section_name,
                        message=f"{section_name.replace('_', ' ').title()} is too brief",
                        suggestion=f"Please provide at least {BRSContentValidator.MIN_SECTION_WORDS} words to ensure this section is comprehensive"
                    )
                )
        
        return ValidationResult(
            valid=len(errors) == 0,
            errors=errors
        )
