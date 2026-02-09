"""Unit tests for error handling utilities."""

import pytest
from src.utils.error_handling import ErrorSanitizer, CircuitBreaker


class TestErrorSanitizer:
    """Tests for error message sanitization."""
    
    def test_removes_file_paths(self):
        """Test that file paths are removed from error messages."""
        error = Exception("Error in /home/user/project/src/main.py at line 42")
        sanitized = ErrorSanitizer.sanitize_error_message(error)
        
        assert "/home/user/project/src/main.py" not in sanitized
        assert "[file]" in sanitized
    
    def test_removes_credentials(self):
        """Test that credentials are removed from error messages."""
        error = Exception("Authentication failed: token=abc123xyz password=secret123")
        sanitized = ErrorSanitizer.sanitize_error_message(error)
        
        assert "abc123xyz" not in sanitized
        assert "secret123" not in sanitized
        assert "[REDACTED]" in sanitized
    
    def test_removes_api_keys(self):
        """Test that API keys are removed."""
        error = Exception("Invalid api_key: sk-1234567890abcdef")
        sanitized = ErrorSanitizer.sanitize_error_message(error)
        
        assert "sk-1234567890abcdef" not in sanitized
        assert "[REDACTED]" in sanitized
    
    def test_removes_bearer_tokens(self):
        """Test that Bearer tokens are removed."""
        error = Exception("Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9")
        sanitized = ErrorSanitizer.sanitize_error_message(error)
        
        assert "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" not in sanitized
        assert "[REDACTED]" in sanitized
    
    def test_removes_email_addresses(self):
        """Test that email addresses are removed."""
        error = Exception("User john.doe@example.com not found")
        sanitized = ErrorSanitizer.sanitize_error_message(error)
        
        assert "john.doe@example.com" not in sanitized
        assert "[email]" in sanitized
    
    def test_user_friendly_message_for_connection_error(self):
        """Test user-friendly message generation for connection errors."""
        error = ConnectionError("Failed to connect to host")
        message = ErrorSanitizer.get_user_friendly_message(error)
        
        assert "trouble connecting" in message.lower()
        assert "Failed to connect to host" not in message
    
    def test_user_friendly_message_for_auth_error(self):
        """Test user-friendly message for authentication errors."""
        error = Exception("AuthenticationError: Invalid token")
        error.__class__.__name__ = "AuthenticationError"
        message = ErrorSanitizer.get_user_friendly_message(error)
        
        assert "unable to access" in message.lower()
        assert "Invalid token" not in message


class TestCircuitBreaker:
    """Tests for circuit breaker pattern."""
    
    def test_circuit_opens_after_threshold_failures(self):
        """Test that circuit opens after threshold failures."""
        breaker = CircuitBreaker(threshold=3, reset_timeout=60)
        
        def failing_func():
            raise Exception("Service unavailable")
        
        # Fail 3 times
        for _ in range(3):
            with pytest.raises(Exception):
                breaker.call(failing_func)
        
        assert breaker.state == "open"
    
    def test_circuit_stays_closed_on_success(self):
        """Test that circuit stays closed on successful calls."""
        breaker = CircuitBreaker(threshold=3, reset_timeout=60)
        
        def success_func():
            return "success"
        
        result = breaker.call(success_func)
        
        assert result == "success"
        assert breaker.state == "closed"
        assert breaker.failure_count == 0
    
    def test_circuit_resets_after_success(self):
        """Test that failure count resets after success."""
        breaker = CircuitBreaker(threshold=3, reset_timeout=60)
        
        def sometimes_fails(should_fail):
            if should_fail:
                raise Exception("Failed")
            return "success"
        
        # Fail twice
        for _ in range(2):
            with pytest.raises(Exception):
                breaker.call(sometimes_fails, True)
        
        assert breaker.failure_count == 2
        
        # Succeed once
        breaker.call(sometimes_fails, False)
        
        assert breaker.failure_count == 0
        assert breaker.state == "closed"
