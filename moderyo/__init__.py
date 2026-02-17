"""
Moderyo Python SDK — Content moderation made simple.

Usage::

    from moderyo import Moderyo

    client = Moderyo("your-api-key")
    result = client.moderate("Hello world")
    print(result.flagged, result.scores.toxicity)
"""

from .client import ALL_CATEGORIES, AsyncModeryo, Moderyo
from .exceptions import (
    APIError,
    AuthenticationError,
    ModeryoError,
    NetworkError,
    QuotaExceededError,
    RateLimitError,
    TimeoutError,
    ValidationError,
)
from .models import (
    BatchModerationResult,
    Categories,
    CategoryScores,
    DetectedPhrase,
    Highlight,
    LongTextAnalysis,
    LongTextHighlight,
    ModerationRequest,
    ModerationResult,
    PolicyDecision,
    ProcessingInfo,
    SentenceAnalysis,
    SimplifiedScores,
    TriggeredRule,
)

__version__ = "2.0.7"

__all__ = [
    # Clients
    "Moderyo",
    "AsyncModeryo",
    # Models
    "ModerationRequest",
    "ModerationResult",
    "BatchModerationResult",
    "Categories",
    "CategoryScores",
    "SimplifiedScores",
    "PolicyDecision",
    "TriggeredRule",
    "Highlight",
    "DetectedPhrase",
    "LongTextAnalysis",
    "LongTextHighlight",
    "SentenceAnalysis",
    "ProcessingInfo",
    # Errors
    "ModeryoError",
    "AuthenticationError",
    "RateLimitError",
    "ValidationError",
    "APIError",
    "NetworkError",
    "TimeoutError",
    "QuotaExceededError",
    # Constants
    "ALL_CATEGORIES",
]
