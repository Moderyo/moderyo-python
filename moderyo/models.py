"""
Moderyo SDK Data Models.

Pydantic models matching the Moderyo API contract.
Endpoint: POST /v1/moderation
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field


# =============================================================================
# Request
# =============================================================================


class ModerationRequest(BaseModel):
    """Request payload for POST /v1/moderation."""

    input: Union[str, List[str]]
    model: str = "omni-moderation-latest"
    long_text_mode: Optional[bool] = None
    long_text_threshold: Optional[int] = None
    skip_profanity: Optional[bool] = None
    skip_threat: Optional[bool] = None
    skip_masked_word: Optional[bool] = None


# =============================================================================
# Categories — 27 total
# =============================================================================


class Categories(BaseModel):
    """Per-category boolean flags (27 categories)."""

    # Standard (11)
    hate: bool = False
    hate_threatening: bool = Field(default=False, alias="hate/threatening")
    harassment: bool = False
    harassment_threatening: bool = Field(default=False, alias="harassment/threatening")
    self_harm: bool = Field(default=False, alias="self-harm")
    self_harm_intent: bool = Field(default=False, alias="self-harm/intent")
    self_harm_instructions: bool = Field(default=False, alias="self-harm/instructions")
    sexual: bool = False
    sexual_minors: bool = Field(default=False, alias="sexual/minors")
    violence: bool = False
    violence_graphic: bool = Field(default=False, alias="violence/graphic")

    # Moderyo Safety: Self-Harm (4)
    safety_self_harm_ideation: bool = Field(default=False, alias="self_harm_ideation")
    safety_self_harm_intent: bool = Field(default=False, alias="self_harm_intent")
    safety_self_harm_instruction: bool = Field(default=False, alias="self_harm_instruction")
    safety_self_harm_support: bool = Field(default=False, alias="self_harm_support")

    # Moderyo Safety: Violence (4)
    violence_general: bool = False
    violence_severe: bool = False
    violence_instruction: bool = False
    violence_glorification: bool = False

    # Moderyo Safety: Child Protection (4)
    child_sexual_content: bool = False
    minor_sexualization: bool = False
    child_grooming: bool = False
    age_mention_risk: bool = False

    # Moderyo Safety: Extremism (4)
    extremism_violence_call: bool = False
    extremism_propaganda: bool = False
    extremism_support: bool = False
    extremism_symbol_reference: bool = False

    model_config = {"populate_by_name": True, "extra": "allow"}

    def triggered(self) -> List[str]:
        """Return list of triggered category names."""
        return [k for k, v in self.model_dump(by_alias=True).items() if v is True]


class CategoryScores(BaseModel):
    """Per-category confidence scores 0–1 (27 categories)."""

    # Standard (11)
    hate: float = 0.0
    hate_threatening: float = Field(default=0.0, alias="hate/threatening")
    harassment: float = 0.0
    harassment_threatening: float = Field(default=0.0, alias="harassment/threatening")
    self_harm: float = Field(default=0.0, alias="self-harm")
    self_harm_intent: float = Field(default=0.0, alias="self-harm/intent")
    self_harm_instructions: float = Field(default=0.0, alias="self-harm/instructions")
    sexual: float = 0.0
    sexual_minors: float = Field(default=0.0, alias="sexual/minors")
    violence: float = 0.0
    violence_graphic: float = Field(default=0.0, alias="violence/graphic")

    # Moderyo Safety: Self-Harm (4)
    safety_self_harm_ideation: float = Field(default=0.0, alias="self_harm_ideation")
    safety_self_harm_intent: float = Field(default=0.0, alias="self_harm_intent")
    safety_self_harm_instruction: float = Field(default=0.0, alias="self_harm_instruction")
    safety_self_harm_support: float = Field(default=0.0, alias="self_harm_support")

    # Moderyo Safety: Violence (4)
    violence_general: float = 0.0
    violence_severe: float = 0.0
    violence_instruction: float = 0.0
    violence_glorification: float = 0.0

    # Moderyo Safety: Child Protection (4)
    child_sexual_content: float = 0.0
    minor_sexualization: float = 0.0
    child_grooming: float = 0.0
    age_mention_risk: float = 0.0

    # Moderyo Safety: Extremism (4)
    extremism_violence_call: float = 0.0
    extremism_propaganda: float = 0.0
    extremism_support: float = 0.0
    extremism_symbol_reference: float = 0.0

    model_config = {"populate_by_name": True, "extra": "allow"}

    def above(self, threshold: float) -> Dict[str, float]:
        """Return categories with score above *threshold*."""
        return {k: v for k, v in self.model_dump(by_alias=True).items() if isinstance(v, (int, float)) and v > threshold}


# =============================================================================
# Simplified Scores
# =============================================================================


class SimplifiedScores(BaseModel):
    """Policy-boosted aggregate scores 0–1."""

    toxicity: float = 0.0
    hate: float = 0.0
    harassment: float = 0.0
    scam: float = 0.0
    violence: float = 0.0
    fraud: float = 0.0

    model_config = {"extra": "allow"}


# =============================================================================
# Policy Decision
# =============================================================================


class TriggeredRule(BaseModel):
    id: str = ""
    type: str = ""
    category: str = ""
    threshold: float = 0.0
    actual_value: float = 0.0
    matched: bool = False


class Highlight(BaseModel):
    text: str = ""
    category: str = ""
    start_index: int = 0
    end_index: int = 0


class PolicyDecision(BaseModel):
    """Full policy decision from the engine."""

    decision: str = "ALLOW"
    rule_id: str = ""
    rule_name: str = ""
    reason: str = ""
    confidence: float = 0.0
    severity: str = "low"
    triggered_rule: Optional[TriggeredRule] = None
    highlights: Optional[List[Highlight]] = None


# =============================================================================
# Detected Phrases
# =============================================================================


class DetectedPhrase(BaseModel):
    text: str
    label: str  # profanity | insult | scam | threat | hate | violence


# =============================================================================
# Long-Text Analysis
# =============================================================================


class SentenceAnalysis(BaseModel):
    index: int = 0
    text: str = ""
    start: int = 0
    end: int = 0
    char_count: int = 0
    toxicity: float = 0.0
    decision: str = "ALLOW"


class LongTextHighlight(BaseModel):
    text: str = ""
    start: int = 0
    end: int = 0
    score: float = 0.0
    source: str = ""
    basis: str = ""


class ProcessingInfo(BaseModel):
    mode: str = ""
    original_char_count: int = 0
    processed_char_count: int = 0
    original_sentence_count: int = 0
    final_sentence_count: int = 0
    truncated: bool = False
    truncation_reason: Optional[str] = None
    inference_time_ms: int = 0


class LongTextAnalysis(BaseModel):
    overall_toxicity: float = 0.0
    max_toxicity: float = 0.0
    top3_mean_toxicity: float = 0.0
    decision_confidence: float = 0.0
    signal_confidence: float = 0.0
    sentences: List[SentenceAnalysis] = Field(default_factory=list)
    highlights: List[LongTextHighlight] = Field(default_factory=list)
    processing: ProcessingInfo = Field(default_factory=ProcessingInfo)


# =============================================================================
# Moderation Result
# =============================================================================


class ModerationResult(BaseModel):
    """Full response from POST /v1/moderation (transformed)."""

    id: str = ""
    model: str = "omni-moderation-latest"
    flagged: bool = False
    action: str = "allow"

    categories: Categories = Field(default_factory=Categories)
    category_scores: CategoryScores = Field(default_factory=CategoryScores)
    scores: SimplifiedScores = Field(default_factory=SimplifiedScores)

    policy_decision: Optional[PolicyDecision] = None
    detected_phrases: Optional[List[DetectedPhrase]] = None

    mode: Optional[str] = None
    risk: Optional[str] = None
    safety_score: Optional[int] = None

    long_text_analysis: Optional[LongTextAnalysis] = None
    abuse_signals: Optional[Dict[str, Any]] = None
    shadow_decision: Optional[Dict[str, Any]] = None

    @property
    def is_blocked(self) -> bool:
        return self.action == "block"

    @property
    def is_flagged(self) -> bool:
        return self.action == "flag" or self.flagged

    @property
    def is_allowed(self) -> bool:
        return self.action == "allow" and not self.flagged


class BatchModerationResult(BaseModel):
    """Batch moderation summary."""

    results: List[ModerationResult]
    total: int
    flagged_count: int
    blocked_count: int

    @classmethod
    def from_results(cls, results: List[ModerationResult]) -> BatchModerationResult:
        return cls(
            results=results,
            total=len(results),
            flagged_count=sum(1 for r in results if r.flagged),
            blocked_count=sum(1 for r in results if r.is_blocked),
        )
