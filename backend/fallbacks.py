"""
TRACE — Fallback (recovery) behaviour.

A fallback is NOT an AI answer and NOT an assessment of the candidate. It is the
deterministic, clearly labelled result TRACE returns when it cannot produce a verified
result for a requirement:

* AI analysis is switched off (TRACE_PROVIDER=fallback) or Gemini is not configured;
* the Gemini call timed out, failed or was rejected;
* Gemini's output was not valid structured JSON, omitted the requirement, or was
  internally inconsistent (e.g. "found" without a quote);
* Gemini's quote could not be found word-for-word in the extracted CV text.

Every fallback result has ``provider="fallback"``, ``model=None`` and
``status="needs_review"``. It carries no CV excerpt, asserts nothing about whether the
requirement is present or absent, and gives a safe ``fallback_reason`` (never exception
text, keys or provider internals). Its question is a fixed TRACE template, not AI output.

This module deliberately contains NO per-candidate answers. (The hand-written reference
labels for the fictional demo CVs live in ``data/demo/reference_labels.json`` and are
used only by automated tests — never returned by the API.)
"""

from __future__ import annotations

from backend import config
from backend.models import (
    CitationCheck,
    EvidenceStatus,
    FallbackReason,
    Provider,
    Requirement,
    RequirementResult,
)

# Course-approved fallback wording (Week 5/6 deliverables), kept verbatim.
APPROVED_FALLBACK_TEXT = (
    "I couldn’t verify an answer from the selected CV and confirmed job requirements. "
    "I won’t guess. Review the source text, try again, or hand this item to the human interviewer."
)

# Safe, user-facing reasons. No exception messages or provider details are ever included.
FALLBACK_REASONS: dict[str, str] = {
    "offline_mode": (
        "AI analysis is switched off on this server (TRACE_PROVIDER=fallback), so Gemini was not called."
    ),
    "gemini_not_configured": (
        "Gemini is not configured on this server (no API key is set), so Gemini was not called."
    ),
    "gemini_timeout": "Gemini did not respond within {timeout} seconds, so no AI result is available.",
    "gemini_unavailable": (
        "Gemini could not be reached or was temporarily unavailable (for example: service busy, "
        "rate limit or network problem). No AI result is available."
    ),
    "gemini_rejected": (
        "Gemini rejected the request. The server's API key, model name or quota may need attention."
    ),
    "invalid_model_output": (
        "Gemini replied, but its answer was not in the required structured format, so TRACE discarded it."
    ),
    "item_missing": "Gemini's answer did not include a result for this requirement.",
    "invalid_item": (
        "Gemini's result for this requirement was incomplete or inconsistent (for example, 'found' "
        "without a quote), so TRACE discarded it."
    ),
    "citation_not_verified": (
        "Gemini quoted text that TRACE could not find word-for-word in the extracted CV text. "
        "The unverified quote and its explanation are not shown."
    ),
    "excerpt_too_short": (
        "Gemini's quote was too short (fewer than three words) to count as verifiable evidence."
    ),
}


def fallback_reason(code: str) -> FallbackReason:
    template = FALLBACK_REASONS.get(code, "TRACE could not produce a verified result.")
    return FallbackReason(code=code, message=template.format(timeout=config.GEMINI_TIMEOUT_SECONDS))


def template_question(requirement: Requirement) -> str:
    """Neutral, job-related question built from the interviewer's own requirement wording."""
    return f"Could you tell me about your experience related to “{requirement.label}”?"


def make_fallback_result(requirement: Requirement, reason_code: str, *, citation_failed: bool = False) -> RequirementResult:
    """Conservative 'Needs human review' result. Makes no claim about the candidate."""
    return RequirementResult(
        requirement_id=requirement.id,
        requirement_label=requirement.label,
        status=EvidenceStatus.NEEDS_REVIEW,
        excerpt="",
        location=None,
        explanation=APPROVED_FALLBACK_TEXT,
        explanation_source="trace_fallback",
        suggested_question=template_question(requirement),
        question_source="trace_template",
        provider=Provider.FALLBACK,
        model=None,
        fallback_reason=fallback_reason(reason_code),
        citation_verified=False,
        citation_check=CitationCheck.FAILED if citation_failed else CitationCheck.NOT_APPLICABLE,
        citation_note=(
            "A quote was offered but failed verification, so it is hidden."
            if citation_failed
            else "No quote: nothing was verified for this requirement."
        ),
    )

