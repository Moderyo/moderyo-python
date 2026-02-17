#!/usr/bin/env python3
"""
Moderyo Python SDK — Playground Examples
=========================================

Comprehensive examples covering every feature of the Moderyo moderation API.

Usage:
    export MODERYO_API_KEY="your-api-key"
    python playground.py
"""

from __future__ import annotations

import asyncio
import os
import sys

# Add parent dir so we can import the local SDK during development
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from moderyo import (
    ALL_CATEGORIES,
    AsyncModeryo,
    AuthenticationError,
    Moderyo,
    ModerationResult,
    RateLimitError,
    ValidationError,
)

API_KEY = os.environ.get("MODERYO_API_KEY", "test-key")
BASE_URL = os.environ.get("MODERYO_BASE_URL", "https://api.moderyo.com")

DIVIDER = "=" * 60


def print_header(title: str) -> None:
    print(f"\n{DIVIDER}")
    print(f"  {title}")
    print(DIVIDER)


def print_result(result: ModerationResult) -> None:
    print(f"  Flagged : {result.flagged}")
    print(f"  Action  : {result.action}")
    print(f"  Scores  : toxicity={result.scores.toxicity:.3f}, hate={result.scores.hate:.3f}, "
          f"harassment={result.scores.harassment:.3f}, violence={result.scores.violence:.3f}")


# =============================================================================
# 1. Basic moderation
# =============================================================================
def example_basic() -> None:
    print_header("1. Basic Moderation")

    client = Moderyo(API_KEY, base_url=BASE_URL)
    result = client.moderate("Hello, this is a friendly message!")

    print_result(result)
    print(f"  is_allowed: {result.is_allowed}")
    client.close()


# =============================================================================
# 2. Harmful content + simplified scores
# =============================================================================
def example_harmful() -> None:
    print_header("2. Harmful Content + Simplified Scores")

    client = Moderyo(API_KEY, base_url=BASE_URL)
    result = client.moderate("I will kill you and your family")

    print_result(result)
    print(f"\n  Simplified scores:")
    for field in ["toxicity", "hate", "harassment", "scam", "violence", "fraud"]:
        val = getattr(result.scores, field, 0)
        bar = "█" * int(val * 20)
        print(f"    {field:>12}: {val:.3f} {bar}")
    client.close()


# =============================================================================
# 3. Policy decision + detected phrases
# =============================================================================
def example_policy_decision() -> None:
    print_header("3. Policy Decision + Detected Phrases")

    client = Moderyo(API_KEY, base_url=BASE_URL)
    result = client.moderate("You stupid idiot, I'll hack your account")

    print_result(result)

    if result.policy_decision:
        pd = result.policy_decision
        print(f"\n  Policy Decision:")
        print(f"    decision   : {pd.decision}")
        print(f"    rule       : {pd.rule_name} ({pd.rule_id})")
        print(f"    reason     : {pd.reason}")
        print(f"    severity   : {pd.severity}")
        print(f"    confidence : {pd.confidence:.3f}")

        if pd.triggered_rule:
            tr = pd.triggered_rule
            print(f"    triggered  : {tr.category} (threshold={tr.threshold}, actual={tr.actual_value:.3f})")

        if pd.highlights:
            print(f"    highlights :")
            for h in pd.highlights:
                print(f"      - \"{h.text}\" [{h.category}] ({h.start_index}:{h.end_index})")

    if result.detected_phrases:
        print(f"\n  Detected Phrases:")
        for dp in result.detected_phrases:
            print(f"    - \"{dp.text}\" → {dp.label}")
    client.close()


# =============================================================================
# 4. Long-text analysis
# =============================================================================
def example_long_text() -> None:
    print_header("4. Long-Text Analysis")

    long_article = (
        "This is a long article about online safety. "
        "Most of the content is perfectly fine and educational. "
        "However, some users post really violent threats like 'I will destroy you'. "
        "We need to detect such patterns. "
        "The rest of the article discusses moderation best practices. " * 5
    )

    client = Moderyo(API_KEY, base_url=BASE_URL)
    result = client.moderate(
        long_article,
        long_text_mode=True,
        long_text_threshold=200,
    )

    print_result(result)
    print(f"  Input length: {len(long_article)} chars")

    if result.long_text_analysis:
        lta = result.long_text_analysis
        print(f"\n  Long-Text Analysis:")
        print(f"    overall_toxicity  : {lta.overall_toxicity:.3f}")
        print(f"    max_toxicity      : {lta.max_toxicity:.3f}")
        print(f"    top3_mean_toxicity: {lta.top3_mean_toxicity:.3f}")

        if lta.sentences:
            print(f"\n    Top toxic sentences:")
            sorted_sentences = sorted(lta.sentences, key=lambda s: s.toxicity, reverse=True)[:3]
            for s in sorted_sentences:
                preview = s.text[:60] + "..." if len(s.text) > 60 else s.text
                print(f"      [{s.index}] toxicity={s.toxicity:.3f} → \"{preview}\"")

        print(f"\n    Processing:")
        print(f"      mode        : {lta.processing.mode}")
        print(f"      char_count  : {lta.processing.original_char_count} → {lta.processing.processed_char_count}")
        print(f"      sentences   : {lta.processing.original_sentence_count} → {lta.processing.final_sentence_count}")
        print(f"      truncated   : {lta.processing.truncated}")
        print(f"      inference_ms: {lta.processing.inference_time_ms}")
    client.close()


# =============================================================================
# 5. Toggle flags (skip_profanity, skip_threat, skip_masked_word)
# =============================================================================
def example_toggles() -> None:
    print_header("5. Toggle Flags")

    text = "You damn fool, I'll find where you live"
    client = Moderyo(API_KEY, base_url=BASE_URL)

    # Normal
    r1 = client.moderate(text)
    print(f"  Normal        → flagged={r1.flagged}, toxicity={r1.scores.toxicity:.3f}")

    # Skip profanity
    r2 = client.moderate(text, skip_profanity=True)
    print(f"  skip_profanity→ flagged={r2.flagged}, toxicity={r2.scores.toxicity:.3f}")

    # Skip threat
    r3 = client.moderate(text, skip_threat=True)
    print(f"  skip_threat   → flagged={r3.flagged}, toxicity={r3.scores.toxicity:.3f}")

    # Skip both
    r4 = client.moderate(text, skip_profanity=True, skip_threat=True)
    print(f"  skip_both     → flagged={r4.flagged}, toxicity={r4.scores.toxicity:.3f}")

    client.close()


# =============================================================================
# 6. Mode + risk level
# =============================================================================
def example_mode_risk() -> None:
    print_header("6. Enforce/Shadow Mode + Risk Levels")

    text = "You're such an ugly person"
    client = Moderyo(API_KEY, base_url=BASE_URL)

    # Enforce + conservative (strictest)
    r1 = client.moderate(text, mode="enforce", risk="conservative")
    print(f"  enforce + conservative → action={r1.action}, flagged={r1.flagged}")

    # Shadow + balanced (logging only)
    r2 = client.moderate(text, mode="shadow", risk="balanced")
    print(f"  shadow  + balanced     → action={r2.action}, flagged={r2.flagged}")
    if r2.shadow_decision:
        print(f"    shadow_decision: {r2.shadow_decision}")

    # Enforce + aggressive (most permissive)
    r3 = client.moderate(text, mode="enforce", risk="aggressive")
    print(f"  enforce + aggressive   → action={r3.action}, flagged={r3.flagged}")

    client.close()


# =============================================================================
# 7. Debug mode
# =============================================================================
def example_debug() -> None:
    print_header("7. Debug Mode")

    client = Moderyo(API_KEY, base_url=BASE_URL)
    result = client.moderate("This is a test message", debug=True)

    print_result(result)
    print(f"  abuse_signals: {result.abuse_signals}")
    client.close()


# =============================================================================
# 8. Batch moderation
# =============================================================================
def example_batch() -> None:
    print_header("8. Batch Moderation")

    texts = [
        "Hello, how are you?",
        "I hate everyone in this group",
        "Buy cheap pills at scam-site.com",
        "The weather is beautiful today",
        "I will destroy your computer",
    ]

    client = Moderyo(API_KEY, base_url=BASE_URL)
    batch = client.moderate_batch(texts)

    print(f"  Total   : {batch.total}")
    print(f"  Flagged : {batch.flagged_count}")
    print(f"  Blocked : {batch.blocked_count}")
    print()
    for i, r in enumerate(batch.results):
        status = "🚫" if r.is_blocked else ("⚠️" if r.is_flagged else "✅")
        preview = texts[i][:40]
        print(f"  {status} [{r.action:>5}] \"{preview}\"")

    client.close()


# =============================================================================
# 9. Error handling
# =============================================================================
def example_errors() -> None:
    print_header("9. Error Handling")

    # Bad API key
    try:
        bad_client = Moderyo("invalid-key", base_url=BASE_URL)
        bad_client.moderate("test")
    except AuthenticationError as e:
        print(f"  AuthenticationError: {e}")
    except Exception as e:
        print(f"  Caught: {type(e).__name__}: {e}")

    # Empty input (validation)
    try:
        client = Moderyo(API_KEY, base_url=BASE_URL)
        client.moderate("")
    except ValidationError as e:
        print(f"  ValidationError: {e}")
    except Exception as e:
        print(f"  Caught: {type(e).__name__}: {e}")


# =============================================================================
# 10. Gaming — player-id
# =============================================================================
def example_gaming() -> None:
    print_header("10. Gaming Use-Case (Player ID)")

    client = Moderyo(API_KEY, base_url=BASE_URL)
    result = client.moderate(
        "gg noob, uninstall the game",
        player_id="player_12345",
        mode="enforce",
        risk="balanced",
    )

    print_result(result)
    print(f"  Player ID sent via X-Moderyo-Player-Id header")
    client.close()


# =============================================================================
# 11. All 27 categories
# =============================================================================
def example_all_categories() -> None:
    print_header("11. All 27 Categories")

    print(f"  Total categories: {len(ALL_CATEGORIES)}")
    print()

    groups = {
        "Standard (11)": ALL_CATEGORIES[:11],
        "Safety: Self-Harm (4)": ALL_CATEGORIES[11:15],
        "Safety: Violence (4)": ALL_CATEGORIES[15:19],
        "Safety: Child Protection (4)": ALL_CATEGORIES[19:23],
        "Safety: Extremism (4)": ALL_CATEGORIES[23:27],
    }

    for group_name, cats in groups.items():
        print(f"  {group_name}:")
        for cat in cats:
            print(f"    • {cat}")
        print()


# =============================================================================
# 12. Context manager + health check
# =============================================================================
def example_context_manager() -> None:
    print_header("12. Context Manager + Health Check")

    with Moderyo(API_KEY, base_url=BASE_URL) as client:
        try:
            health = client.health_check()
            print(f"  Health: {health}")
        except Exception as e:
            print(f"  Health check error: {e}")

        result = client.moderate("Testing the context manager pattern")
        print_result(result)


# =============================================================================
# 13. Async client
# =============================================================================
async def example_async() -> None:
    print_header("13. Async Client")

    async with AsyncModeryo(API_KEY, base_url=BASE_URL) as client:
        # Concurrent moderation
        results = await asyncio.gather(
            client.moderate("Hello, world!"),
            client.moderate("I hate you so much"),
            client.moderate("Buy now, limited offer!!!"),
        )

        for i, r in enumerate(results):
            print(f"  [{i+1}] flagged={r.flagged}, action={r.action}, toxicity={r.scores.toxicity:.3f}")

        # Async batch
        batch = await client.moderate_batch([
            "This is fine",
            "Violent threat incoming",
        ])
        print(f"\n  Async batch: total={batch.total}, flagged={batch.flagged_count}")


# =============================================================================
# Main
# =============================================================================
EXAMPLES = {
    "1": ("Basic Moderation", example_basic),
    "2": ("Harmful Content + Scores", example_harmful),
    "3": ("Policy Decision + Detected Phrases", example_policy_decision),
    "4": ("Long-Text Analysis", example_long_text),
    "5": ("Toggle Flags", example_toggles),
    "6": ("Mode + Risk Levels", example_mode_risk),
    "7": ("Debug Mode", example_debug),
    "8": ("Batch Moderation", example_batch),
    "9": ("Error Handling", example_errors),
    "10": ("Gaming (Player ID)", example_gaming),
    "11": ("All 27 Categories", example_all_categories),
    "12": ("Context Manager + Health", example_context_manager),
    "13": ("Async Client", example_async),
}


def main() -> None:
    print("\n🛡️  Moderyo Python SDK — Playground")
    print(f"   Version: 0.2.0")
    print(f"   Base URL: {BASE_URL}")
    print(f"   API Key: {API_KEY[:8]}..." if len(API_KEY) > 8 else f"   API Key: {API_KEY}")

    if len(sys.argv) > 1:
        # Run specific example(s)
        for num in sys.argv[1:]:
            if num in EXAMPLES:
                name, fn = EXAMPLES[num]
                if asyncio.iscoroutinefunction(fn):
                    asyncio.run(fn())
                else:
                    fn()
            else:
                print(f"\n  Unknown example: {num}")
    else:
        # Run all
        for num in sorted(EXAMPLES.keys(), key=int):
            name, fn = EXAMPLES[num]
            try:
                if asyncio.iscoroutinefunction(fn):
                    asyncio.run(fn())
                else:
                    fn()
            except Exception as e:
                print(f"  ❌ Error: {type(e).__name__}: {e}")

    print(f"\n{DIVIDER}")
    print("  Done! 🎉")
    print(DIVIDER)


if __name__ == "__main__":
    main()
