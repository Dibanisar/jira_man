"""Error handling utilities and sanitization."""

import re
import traceback
from typing import Optional


class ErrorSanitizer:
    """Sanitizes error messages to remove sensitive information."""
    
    @staticmethod
    def sanitize_error_message(error: Exception) -> str:
        """Remove sensitive information from error messages."""
        message = str(error)
        
        # Remove file paths
        message = re.sub(r'\/[^\s]+\.(py|js|ts)', '[file]', message)
        message = re.sub(r'[A-Z]:\\[^\s]+\.(py|js|ts)', '[file]', message)
        
        # Remove stack trace indicators
        message = re.sub(r'at \w+\.\w+', '', message)
        message = re.sub(r'File "[^"]+", line \d+', '[file]', message)
        
        # Remove credentials and tokens
        message = re.sub(r'token[=:]\s*\S+', 'token=[REDACTED]', message, flags=re.IGNORECASE)
        message = re.sub(r'password[=:]\s*\S+', 'password=[REDACTED]', message, flags=re.IGNORECASE)
        message = re.sub(r'api[_-]?key[=:]\s*\S+', 'api_key=[REDACTED]', message, flags=re.IGNORECASE)
        message = re.sub(r'secret[=:]\s*\S+', 'secret=[REDACTED]', message, flags=re.IGNORECASE)
        message = re.sub(r'Bearer\s+\S+', 'Bearer [REDACTED]', message, flags=re.IGNORECASE)
        
        # Remove email addresses
        message = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[email]', message)
        
        return message.strip()
    
    @staticmethod
    def get_user_friendly_message(error: Exception, context: str = "") -> str:
        """Generate a user-friendly error message."""
        error_type = type(error).__name__
        
        # Map common errors to user-friendly messages
        friendly_messages = {
            "ConnectionError": "I'm having trouble connecting to the service. Please check your internet connection and try again.",
            "TimeoutError": "The request took too long to complete. Please try again in a moment.",
            "AuthenticationError": "I'm unable to access the service at the moment. Our team has been notified.",
            "PermissionError": "You don't have permission to perform this action. Please contact your administrator.",
            "ValidationError": "Some of the information provided doesn't meet the requirements. Please check and try again.",
            "RateLimitError": "We're making too many requests right now. Please wait a moment and try again.",
        }
        
        base_message = friendly_messages.get(error_type, "Something unexpected happened. I've logged the issue for our team.")
        
        if context:
            return f"{base_message} ({context})"
        
        return base_message
    
    @staticmethod
    def should_retry(error: Exception) -> bool:
        """Determine if an error is retryable."""
        retryable_errors = [
            "ConnectionError",
            "TimeoutError",
            "RateLimitError",
            "ServiceUnavailable",
        ]
        
        return type(error).__name__ in retryable_errors


class CircuitBreaker:
    """Circuit breaker pattern for external API calls."""
    
    def __init__(self, threshold: int = 5, reset_timeout: int = 60):
        """
        Initialize circuit breaker.
        
        Args:
            threshold: Number of failures before opening circuit
            reset_timeout: Seconds before attempting to close circuit
        """
        self.threshold = threshold
        self.reset_timeout = reset_timeout
        self.failure_count = 0
        self.last_failure_time: Optional[float] = None
        self.state = "closed"  # closed, open, half-open
    
    def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker protection."""
        import time
        
        if self.state == "open":
            if self.last_failure_time and (time.time() - self.last_failure_time) > self.reset_timeout:
                self.state = "half-open"
            else:
                raise Exception("Circuit breaker is open")
        
        try:
            result = func(*args, **kwargs)
            self.on_success()
            return result
        except Exception as e:
            self.on_failure()
            raise e
    
    def on_success(self):
        """Handle successful call."""
        self.failure_count = 0
        self.state = "closed"
    
    def on_failure(self):
        """Handle failed call."""
        import time
        
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.threshold:
            self.state = "open"
