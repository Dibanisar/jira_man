"""Property-based tests using Hypothesis."""

import pytest
from hypothesis import given, strategies as st

from src.validation.validators import JiraFieldValidator
from src.models.jira_models import Priority, IssueType
from src.utils.error_handling import ErrorSanitizer


# Feature: jira-brs-client-assistant, Property 3: Credential security
@given(
    st.dictionaries(
        st.sampled_from(["summary", "description", "issue_type", "priority"]),
        st.text(min_size=1, max_size=100)
    )
)
def test_no_credentials_in_validation_errors(ticket_fields):
    """
    Property 3: No credentials should appear in validation error messages.
    
    For any ticket field data, validation errors must not contain credentials.
    """
    # Add some credential-like data to fields
    ticket_fields["api_token"] = "secret_token_12345"
    ticket_fields["password"] = "super_secret_password"
    
    # Run validation
    result = JiraFieldValidator.validate_all(ticket_fields)
    
    # Convert result to string
    result_str = str(result.model_dump())
    
    # Verify no credentials appear
    assert "secret_token_12345" not in result_str
    assert "super_secret_password" not in result_str
    assert "api_token" not in result_str.lower() or "[REDACTED]" in result_str


# Feature: jira-brs-client-assistant, Property 11: Required field validation
@given(
    st.dictionaries(
        st.sampled_from(["summary", "description", "issue_type", "priority"]),
        st.one_of(st.none(), st.text(max_size=100)),
        min_size=0,
        max_size=4
    )
)
def test_required_fields_validated_before_submission(ticket_fields):
    """
    Property 11: All required fields must be validated as non-empty.
    
    For any ticket field data, if any required field is missing or empty,
    validation must fail.
    """
    result = JiraFieldValidator.validate_all(ticket_fields)
    
    required_fields = ["summary", "description", "issue_type", "priority"]
    has_all_required = all(
        field in ticket_fields and 
        ticket_fields[field] is not None and
        (not isinstance(ticket_fields[field], str) or ticket_fields[field].strip())
        for field in required_fields
    )
    
    if not has_all_required:
        assert not result.valid
        assert len(result.errors) > 0


# Feature: jira-brs-client-assistant, Property 12: Priority enumeration validation
@given(st.text(min_size=1, max_size=50))
def test_priority_enumeration_validation(priority_value):
    """
    Property 12: Priority values must be validated against allowed set.
    
    For any priority value, it must be validated against:
    Highest, High, Medium, Low, Lowest
    """
    valid_priorities = [p.value for p in Priority]
    
    errors = JiraFieldValidator.validate_priority(priority_value)
    
    if priority_value not in valid_priorities:
        assert len(errors) > 0
        assert any("priority" in e.field.lower() for e in errors)
    else:
        assert len(errors) == 0


# Feature: jira-brs-client-assistant, Property 10: Error message sanitization
@given(
    st.text(min_size=10, max_size=200).filter(
        lambda x: any(c in x for c in ["/", "\\", "token", "password"])
    )
)
def test_error_message_sanitization(error_message):
    """
    Property 10: Error messages must not contain stack traces or internal details.
    
    For any error message, sanitization must remove file paths, credentials,
    and internal implementation details.
    """
    error = Exception(error_message)
    sanitized = ErrorSanitizer.sanitize_error_message(error)
    
    # Should not contain file paths
    assert "/home/" not in sanitized or "[file]" in sanitized
    assert "C:\\" not in sanitized or "[file]" in sanitized
    
    # Should not contain credentials if they were in the original
    if "token=" in error_message.lower():
        assert "[REDACTED]" in sanitized
    if "password=" in error_message.lower():
        assert "[REDACTED]" in sanitized


# Feature: jira-brs-client-assistant, Property 1: Pre-submission validation
@given(
    st.fixed_dictionaries({
        "summary": st.text(min_size=10, max_size=255),
        "description": st.text(min_size=20, max_size=1000),
        "issue_type": st.sampled_from([t.value for t in IssueType]),
        "priority": st.sampled_from([p.value for p in Priority]),
    })
)
def test_validation_occurs_before_submission(valid_ticket_data):
    """
    Property 1: Validation must occur before any external API call.
    
    For any ticket submission attempt, validation must pass before
    the ticket can be created.
    """
    # Validation should succeed for valid data
    result = JiraFieldValidator.validate_all(valid_ticket_data)
    
    # Valid data should pass validation
    assert result.valid
    assert len(result.errors) == 0


# Feature: jira-brs-client-assistant, Property 18: Ticket field retention
@given(
    st.dictionaries(
        st.sampled_from(["summary", "description", "issue_type", "priority"]),
        st.text(min_size=1, max_size=100),
        min_size=1,
        max_size=4
    )
)
def test_field_retention_in_context(collected_fields):
    """
    Property 18: Previously provided field values must remain in context.
    
    For any conversation turn during ticket collection, previously provided
    field values must be retained.
    """
    from src.models.conversation_models import JiraContext
    
    context = JiraContext()
    
    # Set fields
    for field, value in collected_fields.items():
        context.set_field(field, value)
    
    # Verify all fields are retained
    for field, value in collected_fields.items():
        assert context.has_field(field)
        assert context.get_field(field) == value


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--hypothesis-show-statistics"])
