"""
TRACE — API schemas (Pydantic).

Naming conventions used throughout the API and UI:
- "excerpt"      : text copied from the CV (CV-sourced). Only shown when TRACE verified it.
- "explanation"  : written by Gemini (explanation_source="gemini") or by a TRACE
                   fallback rule (explanation_source="trace_fallback"). Never by both.
- "provider"     : "gemini" only when Gemini returned this result and it passed validation;
                   otherwise "fallback".
"""

from __future__ import annotations

from enum import Enum
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator

from backend import config

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class EvidenceStatus(str, Enum):
    FOUND = "found"                # clear, verified quote in the CV
    UNCLEAR = "unclear"            # related, verified quote, but indirect or partial
    NOT_FOUND = "not_found"        # Gemini found no supporting text (not proof of absence)
    NEEDS_REVIEW = "needs_review"  # fallback: TRACE could not verify anything


class Provider(str, Enum):
    GEMINI = "gemini"
    FALLBACK = "fallback"


class CitationCheck(str, Enum):
    VERIFIED = "verified"              # quote found word-for-word in the extracted text
    FAILED = "failed"                  # a quote was offered but could not be verified
    NOT_APPLICABLE = "not_applicable"  # no quote to check (not_found / fallback)


# ---------------------------------------------------------------------------
# Job requirements (written by the interviewer)
# ---------------------------------------------------------------------------

RequirementId = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$"),
]
RequirementLabel = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=config.MAX_REQUIREMENT_LABEL_CHARS),
]
RequirementDescription = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=config.MAX_REQUIREMENT_DESCRIPTION_CHARS),
]
JobTitle = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=config.MAX_JOB_TITLE_CHARS),
]


class Requirement(BaseModel):
    id: RequirementId
    label: RequirementLabel
    description: RequirementDescription = ""


class JobSpec(BaseModel):
    title: JobTitle
    requirements: list[Requirement] = Field(min_length=1, max_length=config.MAX_REQUIREMENTS)

    @model_validator(mode="after")
    def _unique(self) -> "JobSpec":
        ids = [r.id for r in self.requirements]
        if len(set(ids)) != len(ids):
            raise ValueError("Each requirement needs a unique id.")
        labels = [r.label.casefold() for r in self.requirements]
        if len(set(labels)) != len(labels):
            raise ValueError("Two requirements have the same name. Rename or remove the duplicate.")
        return self


# ---------------------------------------------------------------------------
# Documents (uploaded CVs)
# ---------------------------------------------------------------------------


class DocumentSegment(BaseModel):
    """One reliably locatable unit of extracted text: a PDF page, a TXT line or a DOCX paragraph."""

    kind: Literal["page", "line", "paragraph"]
    index: int = Field(description="1-based page, line or paragraph number")
    label: str
    text: str
    heading: Optional[str] = Field(
        default=None, description="DOCX only: nearest heading-styled paragraph above this one"
    )


class DocumentDetail(BaseModel):
    document_id: str
    filename: str
    file_type: Literal["pdf", "txt", "docx"]
    size_bytes: int
    char_count: int
    segment_kind: Literal["page", "line", "paragraph"]
    segment_count: int
    extraction_method: str
    location_support: str = Field(description="Plain-language note on which source locations can be cited")
    warnings: list[str] = Field(default_factory=list)
    is_demo: bool = False
    expires_in_seconds: int
    segments: list[DocumentSegment]


class UploadRejection(BaseModel):
    filename: str
    code: str
    message: str
    recovery: str


class UploadResponse(BaseModel):
    accepted: list[DocumentDetail]
    rejected: list[UploadRejection]


# ---------------------------------------------------------------------------
# Analysis results
# ---------------------------------------------------------------------------


class SourceLocation(BaseModel):
    """Server-derived location of a verified excerpt. Never taken from the model."""

    kind: Literal["page", "line", "paragraph"]
    label: str = Field(description="e.g. 'Page 2', 'Lines 14–15', 'Paragraph 9 · under “Experience”'")
    start: int
    end: int
    heading: Optional[str] = None
    char_start: int = Field(description="Offset into the document text (segments joined with newlines)")
    char_end: int


class FallbackReason(BaseModel):
    code: str
    message: str = Field(description="Safe, non-sensitive explanation for the interviewer")


class RequirementResult(BaseModel):
    requirement_id: str
    requirement_label: str
    status: EvidenceStatus
    excerpt: str = Field(default="", description="Verbatim CV text. Empty unless citation_check == 'verified'.")
    location: Optional[SourceLocation] = None
    explanation: str
    explanation_source: Literal["gemini", "trace_fallback"]
    suggested_question: str = ""
    question_source: Literal["gemini", "trace_template", "none"] = "none"
    question_note: str = ""
    provider: Provider
    model: Optional[str] = Field(default=None, description="Set only when provider == 'gemini'")
    fallback_reason: Optional[FallbackReason] = None
    citation_verified: bool
    citation_check: CitationCheck
    citation_note: str


class CoverageSummary(BaseModel):
    total_requirements: int
    found: int
    unclear: int
    not_found: int
    needs_review: int
    percent: float
    formula: str = "Evidence Coverage = requirements with status Found ÷ all requirements × 100"
    scope_note: str = (
        "Describes evidence documented in this CV only. It is not a measure of the candidate's "
        "suitability, not a ranking and not a hiring recommendation. Requirements that need human "
        "review count as not covered."
    )


class ReviewProvenance(BaseModel):
    provider_summary: Literal["gemini", "fallback", "mixed"]
    gemini_configured: bool
    gemini_called: bool = Field(description="A request was sent to Gemini for this CV")
    gemini_succeeded: bool = Field(description="Gemini returned a readable structured response")
    model: Optional[str] = None
    fallback_reason: Optional[FallbackReason] = Field(
        default=None, description="Why no Gemini result was available for the whole CV, if that happened"
    )
    items_from_gemini: int
    items_from_fallback: int
    quotes_verified: int
    quotes_rejected: int
    route: str = "POST /api/analyze"
    gemini_function: str = "backend.llm_client.request_gemini_review"
    extraction_method: str
    prompt_version: str


class CandidateReview(BaseModel):
    review_id: str
    document_id: str
    filename: str
    is_demo: bool
    job_title: str
    generated_at: str
    items: list[RequirementResult]
    coverage: CoverageSummary
    provenance: ReviewProvenance


class AnalyzeRequest(BaseModel):
    job: JobSpec
    document_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]


# ---------------------------------------------------------------------------
# Human handover
# ---------------------------------------------------------------------------


class HandoverRequest(BaseModel):
    candidate_label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    requirement_label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    status: Optional[EvidenceStatus] = None
    provider: Optional[Provider] = None
    fallback_reason_code: Optional[Annotated[str, StringConstraints(max_length=60)]] = None
    location_label: Annotated[str, StringConstraints(max_length=200)] = ""
    interviewer_note: Annotated[str, StringConstraints(max_length=config.MAX_NOTE_CHARS)] = ""

    @field_validator("interviewer_note", "location_label")
    @classmethod
    def _strip(cls, v: str) -> str:
        return v.strip()


class HandoverResponse(BaseModel):
    success: bool
    message: str
    handover_packet: dict
