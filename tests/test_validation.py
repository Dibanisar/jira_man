"""Unit tests for validation logic."""

import pytest
from src.validation.validators import JiraFieldValidator, BRSContentValidator
from src.models.jira_models import Priority, IssueType


class TestJiraFieldValidator:
    """Tests for Jira field validation."""
    
    def test_empty_summary_is_rejected(self):
        """Test that empty summary is rejected."""
        result = JiraFieldValidator.validate_all({
            "summary": "",
            "description": "Valid description",
            "issue_type": IssueType.BUG.value,
            "priority": Priority.HIGH.value,
        })
        
        assert not result.valid
        assert any(e.field == "summary" for e in result.errors)
    
    def test_whitespace_only_summary_is_rejected(self):
        """Test that summary with only whitespace is rejected."""
        result = JiraFieldValidator.validate_all({
            "summary": "   \t\n  ",
            "description": "Valid description",
            "issue_type": IssueType.BUG.value,
            "priority": Priority.HIGH.value,
        })
        
        assert not result.valid
        assert any(e.field == "summary" for e in result.errors)
    
    def test_short_summary_is_rejected(self):
        """Test that summary shorter than 10 characters is rejected."""
        result = JiraFieldValidator.validate_all({
            "summary": "Short",
            "description": "Valid description",
            "issue_type": IssueType.BUG.value,
            "priority": Priority.HIGH.value,
        })
        
        assert not result.valid
        assert any("too short" in e.message.lower() for e in result.errors)
    
    def test_long_summary_is_rejected(self):
        """Test that summary exceeding 255 characters is rejected."""
        result = JiraFieldValidator.validate_all({
            "summary": "a" * 256,
            "description": "Valid description",
            "issue_type": IssueType.BUG.value,
            "priority": Priority.HIGH.value,
        })
        
        assert not result.valid
        assert any("too long" in e.message.lower() for e in result.errors)
    
    def test_valid_ticket_passes_validation(self):
        """Test that a valid ticket passes all validation."""
        result = JiraFieldValidator.validate_all({
            "summary": "Login page is broken",
            "description": "Users cannot log in with valid credentials",
            "issue_type": IssueType.BUG.value,
            "priority": Priority.HIGH.value,
        })
        
        assert result.valid
        assert len(result.errors) == 0
    
    def test_invalid_priority_is_rejected(self):
        """Test that invalid priority value is rejected."""
        result = JiraFieldValidator.validate_all({
            "summary": "Valid summary here",
            "description": "Valid description",
            "issue_type": IssueType.BUG.value,
            "priority": "SuperUrgent",  # Invalid
        })
        
        assert not result.valid
        assert any(e.field == "priority" for e in result.errors)
    
    def test_missing_required_fields(self):
        """Test that missing required fields are caught."""
        result = JiraFieldValidator.validate_all({
            "summary": "Valid summary",
            # Missing description, issue_type, priority
        })
        
        assert not result.valid
        assert len(result.errors) >= 3  # At least 3 missing fields


class TestBRSContentValidator:
    """Tests for BRS content validation."""
    
    def test_empty_section_is_rejected(self):
        """Test that empty section content is rejected."""
        result = BRSContentValidator.validate_section_content("", "business_overview")
        
        assert not result.valid
        assert len(result.errors) > 0
    
    def test_too_brief_section_is_rejected(self):
        """Test that section with too few words is rejected."""
        result = BRSContentValidator.validate_section_content(
            "Short content",
            "business_overview"
        )
        
        assert not result.valid
        assert any("brief" in e.message.lower() for e in result.errors)
    
    def test_valid_section_passes(self):
        """Test that section with sufficient content passes."""
        content = "This is a comprehensive business overview section with enough words to pass validation requirements."
        result = BRSContentValidator.validate_section_content(
            content,
            "business_overview"
        )
        
        assert result.valid
        assert len(result.errors) == 0
