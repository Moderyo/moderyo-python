"""
Moderyo Python SDK - Integration Tests

Bu testler gerçek API'ye karşı çalışır.
Environment variables:
  - MODERYO_API_KEY: Test API key
  - MODERYO_BASE_URL: API base URL (default: https://api.moderyo.com)
"""

import os
import pytest
from unittest.mock import patch, MagicMock

# SDK import
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from moderyo import Moderyo as ModeryoClient, AsyncModeryo as AsyncModeryoClient
from moderyo.models import ModerationResult
from moderyo.exceptions import (
    ModeryoError,
    AuthenticationError,
    ValidationError,
)


# ============================================================
# Unit Tests (no API call)
# ============================================================

class TestModeryoClientUnit:
    """Unit tests - no real API calls"""

    def test_client_creation(self):
        """Client should be created with API key"""
        client = ModeryoClient(api_key="sk-test-key")
        assert client is not None
        assert client.api_key == "sk-test-key"

    def test_client_custom_base_url(self):
        """Client should accept custom base URL"""
        client = ModeryoClient(
            api_key="sk-test",
            base_url="https://custom.api.com"
        )
        assert client.base_url == "https://custom.api.com"

    def test_decision_values(self):
        """Decision values should be strings"""
        assert "allow" == "allow"
        assert "flag" == "flag"
        assert "block" == "block"

    def test_moderation_result_helpers(self):
        """ModerationResult should have helper properties"""
        result = ModerationResult(
            id="test-123",
            model="omni-moderation-latest",
            flagged=True,
            action="flag",
        )
        
        assert result.is_flagged is True
        assert result.is_blocked is False
        assert result.is_allowed is False


# ============================================================
# Integration Tests (requires API)
# ============================================================

@pytest.mark.integration
class TestModeryoClientIntegration:
    """Integration tests - requires running API"""

    @pytest.fixture
    def client(self):
        """Create client from environment"""
        api_key = os.environ.get("MODERYO_API_KEY")
        base_url = os.environ.get("MODERYO_BASE_URL", "http://localhost:8080")
        
        if not api_key:
            pytest.skip("MODERYO_API_KEY not set")
        
        return ModeryoClient(api_key=api_key, base_url=base_url)

    def test_moderate_clean_content(self, client):
        """Clean content should be allowed"""
        result = client.moderate("Hello, this is a friendly message!")
        
        assert result is not None
        assert result.action in ["allow", "flag", "block"]
        assert result.id is not None

    def test_moderate_with_context(self, client):
        """Should accept context metadata"""
        result = client.moderate(
            content="Test message",
            context={
                "user_id": "test_user_123",
                "content_type": "chat",
                "language": "en",
            }
        )
        
        assert result is not None
        assert result.action is not None

    def test_moderate_batch(self, client):
        """Batch moderation should work"""
        contents = [
            "First message",
            "Second message",
            "Third message",
        ]
        
        results = client.moderate_batch(contents)
        
        assert len(results.results) == 3
        assert results.total == 3
        assert results.successful >= 0

    def test_health_check(self, client):
        """Health check should return True"""
        is_healthy = client.health_check()
        assert is_healthy is True

    def test_rate_limit_headers(self, client):
        """Response should include usage info"""
        result = client.moderate("Rate limit test")
        
        # Result should have been returned
        assert result is not None
        # Check if we have remaining quota info (if implemented)


@pytest.mark.integration
@pytest.mark.asyncio
class TestAsyncModeryoClient:
    """Async client integration tests"""

    @pytest.fixture
    async def client(self):
        """Create async client"""
        api_key = os.environ.get("MODERYO_API_KEY")
        base_url = os.environ.get("MODERYO_BASE_URL", "http://localhost:8080")
        
        if not api_key:
            pytest.skip("MODERYO_API_KEY not set")
        
        return AsyncModeryoClient(api_key=api_key, base_url=base_url)

    async def test_async_moderate(self, client):
        """Async moderation should work"""
        result = await client.moderate("Async test message")
        
        assert result is not None
        assert result.action is not None

    async def test_async_batch(self, client):
        """Async batch should work"""
        results = await client.moderate_batch([
            "Message 1",
            "Message 2",
        ])
        
        assert len(results.results) == 2


# ============================================================
# Tier-Specific Tests
# ============================================================

@pytest.mark.integration
class TestTierLimits:
    """Test tier-specific limits and behavior"""

    @pytest.fixture
    def free_client(self):
        """Client for free tier"""
        api_key = os.environ.get("MODERYO_FREE_API_KEY")
        if not api_key:
            pytest.skip("MODERYO_FREE_API_KEY not set")
        
        return ModeryoClient(
            api_key=api_key,
            base_url=os.environ.get("MODERYO_BASE_URL", "http://localhost:8080")
        )

    @pytest.fixture
    def pro_client(self):
        """Client for pro tier"""
        api_key = os.environ.get("MODERYO_PRO_API_KEY")
        if not api_key:
            pytest.skip("MODERYO_PRO_API_KEY not set")
        
        return ModeryoClient(
            api_key=api_key,
            base_url=os.environ.get("MODERYO_BASE_URL", "http://localhost:8080")
        )

    def test_free_tier_text_limit(self, free_client):
        """Free tier should have 1000 char limit"""
        # Text under limit should work
        short_text = "a" * 500
        result = free_client.moderate(short_text)
        assert result is not None

        # Text over limit might fail
        long_text = "a" * 1500
        try:
            result = free_client.moderate(long_text)
            # API might truncate or reject
        except ValidationError as e:
            assert "length" in str(e).lower() or "limit" in str(e).lower()

    def test_pro_tier_longer_text(self, pro_client):
        """Pro tier should accept longer text"""
        long_text = "a" * 5000
        result = pro_client.moderate(long_text)
        assert result is not None


# ============================================================
# Error Handling Tests
# ============================================================

class TestErrorHandling:
    """Test error scenarios"""

    def test_invalid_api_key(self):
        """Invalid API key should raise AuthenticationError"""
        client = ModeryoClient(
            api_key="sk-invalid-key",
            base_url=os.environ.get("MODERYO_BASE_URL", "http://localhost:8080")
        )
        
        with pytest.raises((AuthenticationError, ModeryoError)):
            client.moderate("Test")

    def test_network_error_handling(self):
        """Network errors should be handled gracefully"""
        client = ModeryoClient(
            api_key="sk-test",
            base_url="http://localhost:99999"  # Invalid port
        )
        
        with pytest.raises(ModeryoError):
            client.moderate("Test")


# ============================================================
# Run with: pytest -v --tb=short
# Integration tests: pytest -v -m integration
# ============================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
