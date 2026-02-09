"""Retry utilities with exponential backoff."""

import asyncio
import time
from typing import Callable, TypeVar, Optional
from functools import wraps

T = TypeVar('T')


class RetryConfig:
    """Configuration for retry behavior."""
    
    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
    ):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
    
    def get_delay(self, attempt: int) -> float:
        """Calculate delay for given attempt number."""
        delay = self.base_delay * (self.exponential_base ** attempt)
        return min(delay, self.max_delay)


def is_retryable_error(error: Exception) -> bool:
    """Check if an error should trigger a retry."""
    retryable_types = [
        "ConnectionError",
        "TimeoutError",
        "RateLimitError",
        "ServiceUnavailable",
    ]
    
    error_name = type(error).__name__
    return error_name in retryable_types or "429" in str(error)


async def retry_async(
    operation: Callable[..., T],
    config: Optional[RetryConfig] = None,
    *args,
    **kwargs
) -> T:
    """
    Retry an async operation with exponential backoff.
    
    Args:
        operation: Async function to retry
        config: Retry configuration
        *args: Arguments to pass to operation
        **kwargs: Keyword arguments to pass to operation
    
    Returns:
        Result of the operation
    
    Raises:
        Exception: If all retries are exhausted
    """
    if config is None:
        config = RetryConfig()
    
    last_error = None
    
    for attempt in range(config.max_retries):
        try:
            return await operation(*args, **kwargs)
        except Exception as error:
            last_error = error
            
            if attempt == config.max_retries - 1:
                raise error
            
            if not is_retryable_error(error):
                raise error
            
            delay = config.get_delay(attempt)
            await asyncio.sleep(delay)
    
    raise last_error


def retry_sync(
    operation: Callable[..., T],
    config: Optional[RetryConfig] = None,
    *args,
    **kwargs
) -> T:
    """
    Retry a synchronous operation with exponential backoff.
    
    Args:
        operation: Function to retry
        config: Retry configuration
        *args: Arguments to pass to operation
        **kwargs: Keyword arguments to pass to operation
    
    Returns:
        Result of the operation
    
    Raises:
        Exception: If all retries are exhausted
    """
    if config is None:
        config = RetryConfig()
    
    last_error = None
    
    for attempt in range(config.max_retries):
        try:
            return operation(*args, **kwargs)
        except Exception as error:
            last_error = error
            
            if attempt == config.max_retries - 1:
                raise error
            
            if not is_retryable_error(error):
                raise error
            
            delay = config.get_delay(attempt)
            time.sleep(delay)
    
    raise last_error


def with_retry(config: Optional[RetryConfig] = None):
    """Decorator to add retry logic to a function."""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            return await retry_async(func, config, *args, **kwargs)
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            return retry_sync(func, config, *args, **kwargs)
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator
