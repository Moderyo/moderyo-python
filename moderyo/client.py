"""
Moderyo SDK Client.

Synchronous and asynchronous clients for the Moderyo Moderation API.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Union

import httpx

from .exceptions import (
    APIError,
    AuthenticationError,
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
    ModerationResult,
    PolicyDecision,
    ProcessingInfo,
    SentenceAnalysis,
    SimplifiedScores,
    TriggeredRule,
)

__version__ = "2.0.7"

DEFAULT_BASE_URL = "https://api.moderyo.com"
DEFAULT_TIMEOUT = 30.0


# =============================================================================
# All 27 Categories
# =============================================================================

ALL_CATEGORIES: list[str] = [
    "hate", "hate/threatening",
    "harassment", "harassment/threatening",
    "self-harm", "self-harm/intent", "self-harm/instructions",
    "sexual", "sexual/minors",
    "violence", "violence/graphic",
    "self_harm_ideation", "self_harm_intent", "self_harm_instruction", "self_harm_support",
    "violence_general", "violence_severe", "violence_instruction", "violence_glorification",
    "child_sexual_content", "minor_sexualization", "child_grooming", "age_mention_risk",
    "extremism_violence_call", "extremism_propaganda", "extremism_support", "extremism_symbol_reference",
]


# =============================================================================
# Response transformer
# =============================================================================


def _transform_response(data: Dict[str, Any]) -> ModerationResult:
    """Transform raw API JSON into a ModerationResult."""

    # results[0] contains the primary moderation output
    result = {}
    results = data.get("results", [])
    if results:
        result = results[0]

    # Categories — fill defaults for all 27
    raw_cats = result.get("categories", {})
    cats_dict = {c: raw_cats.get(c, False) for c in ALL_CATEGORIES}

    raw_scores = result.get("category_scores", {})
    scores_dict = {c: raw_scores.get(c, 0.0) for c in ALL_CATEGORIES}

    # Simplified scores (top-level)
    raw_simple = data.get("scores", {})
    simplified = SimplifiedScores(
        toxicity=raw_simple.get("toxicity", 0.0),
        hate=raw_simple.get("hate", 0.0),
        harassment=raw_simple.get("harassment", 0.0),
        scam=raw_simple.get("scam", 0.0),
        violence=raw_simple.get("violence", 0.0),
        fraud=raw_simple.get("fraud", 0.0),
    )

    # Policy decision
    raw_pd = data.get("policy_decision")
    policy_decision = None
    if raw_pd and isinstance(raw_pd, dict):
        tr = raw_pd.get("triggered_rule")
        triggered_rule = TriggeredRule(**tr) if tr and isinstance(tr, dict) else None

        highlights = None
        raw_hl = raw_pd.get("highlights")
        if raw_hl and isinstance(raw_hl, list):
            highlights = [Highlight(**h) for h in raw_hl]

        policy_decision = PolicyDecision(
            decision=raw_pd.get("decision", "ALLOW"),
            rule_id=raw_pd.get("rule_id", ""),
            rule_name=raw_pd.get("rule_name", ""),
            reason=raw_pd.get("reason", ""),
            confidence=raw_pd.get("confidence", 0.0),
            severity=raw_pd.get("severity", "low"),
            triggered_rule=triggered_rule,
            highlights=highlights,
        )

    # Detected phrases
    raw_dp = data.get("detected_phrases")
    detected_phrases = None
    if raw_dp and isinstance(raw_dp, list):
        detected_phrases = [DetectedPhrase(text=p.get("text", ""), label=p.get("label", "")) for p in raw_dp]

    # Long-text analysis
    raw_lta = data.get("long_text_analysis")
    long_text_analysis = None
    if raw_lta and isinstance(raw_lta, dict):
        sentences = [SentenceAnalysis(**s) for s in raw_lta.get("sentences", [])]
        lt_highlights = [LongTextHighlight(**h) for h in raw_lta.get("highlights", [])]
        processing = ProcessingInfo(**raw_lta.get("processing", {}))
        long_text_analysis = LongTextAnalysis(
            overall_toxicity=raw_lta.get("overall_toxicity", 0.0),
            max_toxicity=raw_lta.get("max_toxicity", 0.0),
            top3_mean_toxicity=raw_lta.get("top3_mean_toxicity", 0.0),
            decision_confidence=raw_lta.get("decision_confidence", 0.0),
            signal_confidence=raw_lta.get("signal_confidence", 0.0),
            sentences=sentences,
            highlights=lt_highlights,
            processing=processing,
        )

    # Determine action
    action = "allow"
    if policy_decision:
        action = policy_decision.decision.lower()
    elif result.get("flagged"):
        action = "flag"

    return ModerationResult(
        id=data.get("id", ""),
        model=data.get("model", "omni-moderation-latest"),
        flagged=result.get("flagged", False),
        action=action,
        categories=Categories(**cats_dict),
        category_scores=CategoryScores(**scores_dict),
        scores=simplified,
        policy_decision=policy_decision,
        detected_phrases=detected_phrases,
        mode=data.get("mode"),
        risk=data.get("risk"),
        safety_score=data.get("safety_score"),
        long_text_analysis=long_text_analysis,
        abuse_signals=data.get("abuse_signals"),
        shadow_decision=data.get("shadow_decision"),
    )


def _build_body(
    input: Union[str, List[str]],
    *,
    model: str = "omni-moderation-latest",
    long_text_mode: Optional[bool] = None,
    long_text_threshold: Optional[int] = None,
    skip_profanity: Optional[bool] = None,
    skip_threat: Optional[bool] = None,
    skip_masked_word: Optional[bool] = None,
) -> Dict[str, Any]:
    body: Dict[str, Any] = {"input": input, "model": model}
    if long_text_mode is not None:
        body["long_text_mode"] = long_text_mode
    if long_text_threshold is not None:
        body["long_text_threshold"] = long_text_threshold
    if skip_profanity is not None:
        body["skip_profanity"] = skip_profanity
    if skip_threat is not None:
        body["skip_threat"] = skip_threat
    if skip_masked_word is not None:
        body["skip_masked_word"] = skip_masked_word
    return body


def _build_headers(
    api_key: str,
    *,
    mode: Optional[str] = None,
    risk: Optional[str] = None,
    debug: Optional[bool] = None,
    player_id: Optional[str] = None,
) -> Dict[str, str]:
    headers: Dict[str, str] = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": f"moderyo-python/{__version__}",
    }
    if mode:
        headers["X-Moderyo-Mode"] = mode
    if risk:
        headers["X-Moderyo-Risk"] = risk
    if debug:
        headers["X-Moderyo-Debug"] = "true"
    if player_id:
        headers["X-Moderyo-Player-Id"] = player_id
    return headers


def _handle_error(response: httpx.Response) -> None:
    """Raise the appropriate SDK error from an HTTP response."""
    status = response.status_code
    try:
        body = response.json()
        message = body.get("error", {}).get("message", response.text) if isinstance(body, dict) else response.text
    except Exception:
        message = response.text

    if status == 401:
        raise AuthenticationError(message)
    elif status == 429:
        retry_after = response.headers.get("Retry-After")
        raise RateLimitError(message, retry_after=float(retry_after) if retry_after else None)
    elif status == 402:
        raise QuotaExceededError(message)
    elif status == 400 or status == 422:
        raise ValidationError(message)
    else:
        raise APIError(message, status_code=status)


# =============================================================================
# Synchronous Client
# =============================================================================


class Moderyo:
    """Synchronous Moderyo moderation client."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = 2,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self._client = httpx.Client(timeout=timeout)

    # ---- Public API --------------------------------------------------------

    def moderate(
        self,
        input: Union[str, List[str]],
        *,
        model: str = "omni-moderation-latest",
        long_text_mode: Optional[bool] = None,
        long_text_threshold: Optional[int] = None,
        skip_profanity: Optional[bool] = None,
        skip_threat: Optional[bool] = None,
        skip_masked_word: Optional[bool] = None,
        mode: Optional[str] = None,
        risk: Optional[str] = None,
        debug: Optional[bool] = None,
        player_id: Optional[str] = None,
    ) -> ModerationResult:
        """Moderate text content.

        Args:
            input: Text string or list of strings to moderate.
            model: Model to use (default ``omni-moderation-latest``).
            long_text_mode: Enable long-text sentence analysis.
            long_text_threshold: Character threshold for long-text mode.
            skip_profanity: Skip profanity detection.
            skip_threat: Skip threat detection.
            skip_masked_word: Skip masked-word detection.
            mode: ``enforce`` or ``shadow``.
            risk: ``conservative``, ``balanced``, or ``aggressive``.
            debug: Return debug information.
            player_id: Player ID for gaming use-cases.

        Returns:
            ModerationResult with categories, scores, policy decision, etc.
        """
        body = _build_body(
            input,
            model=model,
            long_text_mode=long_text_mode,
            long_text_threshold=long_text_threshold,
            skip_profanity=skip_profanity,
            skip_threat=skip_threat,
            skip_masked_word=skip_masked_word,
        )
        headers = _build_headers(self.api_key, mode=mode, risk=risk, debug=debug, player_id=player_id)
        data = self._request("POST", "/v1/moderation", json=body, headers=headers)
        return _transform_response(data)

    def moderate_batch(
        self,
        texts: List[str],
        **kwargs: Any,
    ) -> BatchModerationResult:
        """Moderate multiple texts individually and collect results."""
        results = [self.moderate(text, **kwargs) for text in texts]
        return BatchModerationResult.from_results(results)

    def health_check(self) -> Dict[str, Any]:
        """Check API health."""
        return self._request("GET", "/health")

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> Moderyo:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    # ---- Internal ----------------------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        if headers is None:
            headers = _build_headers(self.api_key)

        last_exc: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = self._client.request(method, url, json=json, headers=headers)
                if resp.status_code >= 400:
                    # Retry on 429 / 5xx
                    if resp.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                        retry_after = resp.headers.get("Retry-After")
                        wait = float(retry_after) if retry_after else min(2 ** attempt, 8)
                        time.sleep(wait)
                        continue
                    _handle_error(resp)
                return resp.json()
            except (AuthenticationError, ValidationError, QuotaExceededError):
                raise
            except httpx.TimeoutException as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(min(2 ** attempt, 8))
                    continue
                raise TimeoutError(f"Request timed out after {self.timeout}s") from exc
            except httpx.HTTPError as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(min(2 ** attempt, 8))
                    continue
                raise NetworkError(f"Network error: {exc}") from exc

        raise NetworkError(f"Request failed after {self.max_retries + 1} attempts") from last_exc


# =============================================================================
# Async Client
# =============================================================================


class AsyncModeryo:
    """Asynchronous Moderyo moderation client (httpx + asyncio)."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = 2,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self._client = httpx.AsyncClient(timeout=timeout)

    # ---- Public API --------------------------------------------------------

    async def moderate(
        self,
        input: Union[str, List[str]],
        *,
        model: str = "omni-moderation-latest",
        long_text_mode: Optional[bool] = None,
        long_text_threshold: Optional[int] = None,
        skip_profanity: Optional[bool] = None,
        skip_threat: Optional[bool] = None,
        skip_masked_word: Optional[bool] = None,
        mode: Optional[str] = None,
        risk: Optional[str] = None,
        debug: Optional[bool] = None,
        player_id: Optional[str] = None,
    ) -> ModerationResult:
        """Moderate text content asynchronously."""
        body = _build_body(
            input,
            model=model,
            long_text_mode=long_text_mode,
            long_text_threshold=long_text_threshold,
            skip_profanity=skip_profanity,
            skip_threat=skip_threat,
            skip_masked_word=skip_masked_word,
        )
        headers = _build_headers(self.api_key, mode=mode, risk=risk, debug=debug, player_id=player_id)
        data = await self._request("POST", "/v1/moderation", json=body, headers=headers)
        return _transform_response(data)

    async def moderate_batch(
        self,
        texts: List[str],
        **kwargs: Any,
    ) -> BatchModerationResult:
        import asyncio

        tasks = [self.moderate(text, **kwargs) for text in texts]
        results = await asyncio.gather(*tasks)
        return BatchModerationResult.from_results(list(results))

    async def health_check(self) -> Dict[str, Any]:
        return await self._request("GET", "/health")

    async def close(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> AsyncModeryo:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

    # ---- Internal ----------------------------------------------------------

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        import asyncio

        url = f"{self.base_url}{path}"
        if headers is None:
            headers = _build_headers(self.api_key)

        last_exc: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = await self._client.request(method, url, json=json, headers=headers)
                if resp.status_code >= 400:
                    if resp.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                        retry_after = resp.headers.get("Retry-After")
                        wait = float(retry_after) if retry_after else min(2 ** attempt, 8)
                        await asyncio.sleep(wait)
                        continue
                    _handle_error(resp)
                return resp.json()
            except (AuthenticationError, ValidationError, QuotaExceededError):
                raise
            except httpx.TimeoutException as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    await asyncio.sleep(min(2 ** attempt, 8))
                    continue
                raise TimeoutError(f"Request timed out after {self.timeout}s") from exc
            except httpx.HTTPError as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    await asyncio.sleep(min(2 ** attempt, 8))
                    continue
                raise NetworkError(f"Network error: {exc}") from exc

        raise NetworkError(f"Request failed after {self.max_retries + 1} attempts") from last_exc
