"""
Retry logic with exponential backoff for CyberSeal6x API client
"""

import time
import random
from typing import Callable, TypeVar, Optional
from functools import wraps

import httpx
from .exceptions import APIError, RateLimitError

T = TypeVar('T')


def should_retry(exception: Exception) -> bool:
    """Determine if request should be retried."""
    if isinstance(exception, httpx.TimeoutException):
        return True
    if isinstance(exception, httpx.NetworkError):
        return True
    if isinstance(exception, httpx.ConnectError):
        return True
    if isinstance(exception, APIError):
        # Retry on 5xx errors but not 4xx (except 429)
        if exception.status_code:
            return exception.status_code >= 500
    if isinstance(exception, RateLimitError):
        # Don't auto-retry rate limits (client should handle)
        return False
    return False


def calculate_backoff(
    attempt: int,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    jitter: bool = True
) -> float:
    """
    Calculate exponential backoff delay with optional jitter.
    
    Args:
        attempt: Retry attempt number (0-indexed)
        base_delay: Base delay in seconds
        max_delay: Maximum delay in seconds
        jitter: Add random jitter to prevent thundering herd
    
    Returns:
        Delay in seconds
    """
    delay = min(base_delay * (2 ** attempt), max_delay)
    
    if jitter:
        # Add ±25% jitter
        jitter_amount = delay * 0.25
        delay = delay + random.uniform(-jitter_amount, jitter_amount)
    
    return max(0, delay)


def retry_with_backoff(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    jitter: bool = True,
):
    """
    Decorator to retry function with exponential backoff.
    
    Args:
        max_attempts: Maximum number of attempts (including initial)
        base_delay: Base delay between retries in seconds
        max_delay: Maximum delay between retries
        jitter: Add random jitter to delays
    
    Example:
        @retry_with_backoff(max_attempts=3)
        def make_api_call():
            return client.get("/endpoint")
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            last_exception: Optional[Exception] = None
            
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    
                    # Check if we should retry
                    if not should_retry(e):
                        raise
                    
                    # Don't sleep on last attempt
                    if attempt < max_attempts - 1:
                        delay = calculate_backoff(attempt, base_delay, max_delay, jitter)
                        time.sleep(delay)
            
            # All retries exhausted
            if last_exception:
                raise last_exception
            
            raise APIError("Unexpected retry exhaustion")
        
        return wrapper
    return decorator


class RetryConfig:
    """Configuration for retry behavior."""
    
    def __init__(
        self,
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 30.0,
        jitter: bool = True,
    ):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.jitter = jitter
    
    def execute_with_retry(self, func: Callable[..., T], *args, **kwargs) -> T:
        """
        Execute function with retry logic.
        
        Args:
            func: Function to execute
            *args: Positional arguments
            **kwargs: Keyword arguments
        
        Returns:
            Function result
        
        Raises:
            Last exception if all retries fail
        """
        last_exception: Optional[Exception] = None
        
        for attempt in range(self.max_attempts):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_exception = e
                
                if not should_retry(e):
                    raise
                
                if attempt < self.max_attempts - 1:
                    delay = calculate_backoff(
                        attempt,
                        self.base_delay,
                        self.max_delay,
                        self.jitter
                    )
                    time.sleep(delay)
        
        if last_exception:
            raise last_exception
        
        raise APIError("Unexpected retry exhaustion")
