"""
Moderyo SDK Exception classes.
"""

from __future__ import annotations

from typing import Any, Dict, Optional


class ModeryoError(Exception):
    """Base exception for all Moderyo SDK errors."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def __str__(self) -> str:
        return self.message


class AuthenticationError(ModeryoError):
    """API key is invalid, expired, or missing (401)."""

    def __init__(self, message: str = "Invalid API key") -> None:
        super().__init__(message)


class RateLimitError(ModeryoError):
    """Rate limit exceeded (429)."""

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        retry_after: Optional[int] = None,
        limit: Optional[int] = None,
        remaining: int = 0,
    ) -> None:
        super().__init__(message)
        self.retry_after = retry_after
        self.limit = limit
        self.remaining = remaining


class ValidationError(ModeryoError):
    """Request validation failed (400)."""

    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        code: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.field = field
        self.code = code


class APIError(ModeryoError):
    """Generic API error response (4xx / 5xx)."""

    def __init__(
        self,
        message: str,
        status_code: int,
        error_type: Optional[str] = None,
        request_id: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_type = error_type
        self.request_id = request_id


class QuotaExceededError(ModeryoError):
    """Quota / plan limit exceeded (402)."""

    def __init__(self, message: str = "Quota exceeded") -> None:
        super().__init__(message)


class NetworkError(ModeryoError):
    """Connection / DNS / timeout failure."""

    def __init__(
        self,
        message: str = "Network error",
        cause: Optional[Exception] = None,
    ) -> None:
        super().__init__(message)
        self.cause = cause


class TimeoutError(ModeryoError):  # noqa: A001
    """Request timed out."""

    def __init__(
        self,
        message: str = "Request timed out",
        timeout: Optional[float] = None,
    ) -> None:
        super().__init__(message)
        self.timeout = timeout
