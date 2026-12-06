"""
TRACE — Analysis orchestration: one CV × the interviewer's requirements.

How a review is produced (also shown in the UI panel "How this review was produced"):

1. The CV text was extracted on the server when the file was uploaded (backend/documents.py).
2. If Gemini is configured, ``llm_client.request_gemini_review`` sends the job title,
   requirements and the extracted CV text to Gemini — one request per CV.
3. Each returned item is validated here: allowed status, non-empty explanation and, for
   "found"/"unclear", a quote that TRACE finds word-for-word in the extracted text
   (backend/verifier.py). TRACE derives the page/line/paragraph location from that match.
4. Anything that is missing, invalid or unverifiable becomes a labelled fallback
   (backend/fallbacks.py) with status "needs_review" and provider "fallback".
5. Evidence Coverage = requirements with status "found" ÷ all requirements × 100.

No stored or pre-written answers are consulted at any point.
"""

from __future__ import annotations

import logging
import re
import secrets
from datetime import datetime, timezone
from typing import Optional

from backend import config, llm_client
from backend.documents import StoredDocument
from backend.fallbacks import fallback_reason, make_fallback_result, template_question
from backend.models import (
    CandidateReview,
    CitationCheck,
    CoverageSummary,
    EvidenceStatus,
    JobSpec,
    Provider,
    Requirement,
    RequirementResult,
    ReviewProvenance,
)
from backend.verifier import find_excerpt

logger = logging.getLogger("trace.analysis")

_STATUS_ALIASES = {
    "found": EvidenceStatus.FOUND,
    "unclear": EvidenceStatus.UNCLEAR,
    "not_found": EvidenceStatus.NOT_FOUND,
    "not found": EvidenceStatus.NOT_FOUND,
    "no evidence found in cv": EvidenceStatus.NOT_FOUND,
}

# Questions that drift into personal / protected characteristics are replaced by a template.
_PROTECTED_QUESTION = re.compile(
    r"\bhow old\b|\b(date|year) of birth\b|\bwhere are you (originally )?from\b"
    r"|\byour (age|religion|faith|nationality|ethnicity|race|gender|sex|health|medical|marital status"
    r"|family|children|kids|spouse|husband|wife|partner|sexual orientation|disability|disabilities|pregnancy)\b"
    r"|\bare you (married|pregnant|religious|disabled)\b|\bdo you have (children|kids|a disability)\b"
    r"|\bplan(ning)? to have (children|kids|a family)\b",
    re.IGNORECASE,
)


def _clean_str(value: object, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip()[:limit]


def _gemini_question(req: Requirement, raw: dict) -> tuple[str, str, str]:
    """(question, question_source, question_note)"""
    question = _clean_str(raw.get("suggested_question"), 300)
    if not question:
        return template_question(req), "trace_template", "Gemini did not suggest a question; this is a TRACE template."
    if _PROTECTED_QUESTION.search(question):
        return (
            template_question(req),
            "trace_template",
            "Gemini's question was replaced with a TRACE template because it touched on a personal or protected characteristic.",
        )
    return question, "gemini", ""


def validate_gemini_item(req: Requirement, raw: dict, doc: StoredDocument, model: str) -> RequirementResult:
    """Turn one raw Gemini item into a result — or a labelled fallback if it can't be verified."""
    status = _STATUS_ALIASES.get(_clean_str(raw.get("status"), 40).lower().replace("-", "_"))
    explanation = _clean_str(raw.get("explanation"), 900)
    if status is None or not explanation:
        return make_fallback_result(req, "invalid_item")

    question, question_source, question_note = _gemini_question(req, raw)

    if status == EvidenceStatus.NOT_FOUND:
        return RequirementResult(
            requirement_id=req.id,
            requirement_label=req.label,
            status=status,
            excerpt="",
            location=None,
            explanation=explanation,
            explanation_source="gemini",
            suggested_question=question,
            question_source=question_source,  # type: ignore[arg-type]
            question_note=question_note,
            provider=Provider.GEMINI,
            model=model,
            citation_verified=False,
            citation_check=CitationCheck.NOT_APPLICABLE,
            citation_note=(
                "No quote: Gemini reported no supporting text. TRACE cannot verify that something is "
                "absent, so read the CV to confirm. Missing text is not proof the candidate lacks this."
            ),
        )

    excerpt = _clean_str(raw.get("excerpt"), 2000)
    if not excerpt:
        return make_fallback_result(req, "invalid_item")

    match = find_excerpt(excerpt, doc.text)
    if not match.verified:
        code = "excerpt_too_short" if match.reason == "too_short" else "citation_not_verified"
        return make_fallback_result(req, code, citation_failed=True)

    location = doc.location_for(match.start, match.end)  # type: ignore[arg-type]
    return RequirementResult(
        requirement_id=req.id,
        requirement_label=req.label,
        status=status,
        excerpt=match.matched_text,  # the CV's own words, as extracted
        location=location,
        explanation=explanation,
        explanation_source="gemini",
        suggested_question=question,
        question_source=question_source,  # type: ignore[arg-type]
        question_note=question_note,
        provider=Provider.GEMINI,
        model=model,
        citation_verified=True,
        citation_check=CitationCheck.VERIFIED,
        citation_note=f"Quote found word-for-word in the extracted CV text ({location.label}).",
    )


def compute_coverage(items: list[RequirementResult]) -> CoverageSummary:
    total = len(items)
    counts = {s: 0 for s in EvidenceStatus}
    for item in items:
        counts[item.status] += 1
    found = counts[EvidenceStatus.FOUND]
    return CoverageSummary(
        total_requirements=total,
        found=found,
        unclear=counts[EvidenceStatus.UNCLEAR],
        not_found=counts[EvidenceStatus.NOT_FOUND],
        needs_review=counts[EvidenceStatus.NEEDS_REVIEW],
        percent=round(found / total * 100.0, 1) if total else 0.0,
    )


def analyze_document(job: JobSpec, doc: StoredDocument) -> CandidateReview:
    configured = config.gemini_configured()
    gemini_called = False
    gemini_items: Optional[list[dict]] = None
    model: Optional[str] = None
    review_reason_code: Optional[str] = None

    if config.TRACE_PROVIDER != "gemini":
        review_reason_code = "offline_mode"
    elif not configured:
        review_reason_code = "gemini_not_configured"
    else:
        gemini_called = True
        try:
            result = llm_client.request_gemini_review(job.title, job.requirements, doc.text)
            gemini_items, model = result.items, result.model
        except llm_client.GeminiError as exc:
            review_reason_code = exc.code

    items: list[RequirementResult] = []
    if gemini_items is None:
        items = [make_fallback_result(req, review_reason_code or "gemini_unavailable") for req in job.requirements]
    else:
        by_id: dict[str, dict] = {}
        for raw in gemini_items:
            rid = _clean_str(raw.get("requirement_id"), 40)
            if rid and rid not in by_id:
                by_id[rid] = raw
        for req in job.requirements:
            raw = by_id.get(req.id)
            if raw is None:
                items.append(make_fallback_result(req, "item_missing"))
            else:
                items.append(validate_gemini_item(req, raw, doc, model or config.GEMINI_MODEL))

    from_gemini = sum(1 for i in items if i.provider == Provider.GEMINI)
    summary = "gemini" if from_gemini == len(items) else ("fallback" if from_gemini == 0 else "mixed")
    provenance = ReviewProvenance(
        provider_summary=summary,  # type: ignore[arg-type]
        gemini_configured=configured,
        gemini_called=gemini_called,
        gemini_succeeded=gemini_items is not None,
        model=model,
        fallback_reason=fallback_reason(review_reason_code) if review_reason_code else None,
        items_from_gemini=from_gemini,
        items_from_fallback=len(items) - from_gemini,
        quotes_verified=sum(1 for i in items if i.citation_check == CitationCheck.VERIFIED),
        quotes_rejected=sum(1 for i in items if i.citation_check == CitationCheck.FAILED),
        extraction_method=doc.extraction_method,
        prompt_version=llm_client.PROMPT_VERSION,
    )

    fallback_codes = sorted({i.fallback_reason.code for i in items if i.fallback_reason})
    logger.info(
        "analysis complete doc=%s requirements=%d gemini_called=%s summary=%s fallback_codes=%s",
        doc.document_id, len(items), gemini_called, summary, ",".join(fallback_codes) or "-",
    )

    return CandidateReview(
        review_id="rev_" + secrets.token_urlsafe(8),
        document_id=doc.document_id,
        filename=doc.filename,
        is_demo=doc.is_demo,
        job_title=job.title,
        generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        items=items,
        coverage=compute_coverage(items),
        provenance=provenance,
    )
