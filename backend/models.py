"""
TRACE — Pydantic Models
Request/response schemas for the TRACE API endpoints.
"""

from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class EvidenceStatus(str, Enum):
    """Possible evidence outcomes for a single requirement."""
    FOUND = "Found"
    UNCLEAR = "Unclear"
    NOT_FOUND = "No evidence found in CV"


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class EvaluateRequest(BaseModel):
    """Request body for POST /api/evaluate."""
    candidate_id: str = Field(..., description="Candidate identifier, e.g. C-01")
    requirement_id: str = Field(..., description="Requirement identifier, e.g. req-python")


class HandoverRequest(BaseModel):
    """Request body for POST /api/handover."""
    candidate_id: str
    requirement_id: str
    interviewer_note: str = Field(default="", description="Optional note from the interviewer")


# ---------------------------------------------------------------------------
# Response schemas  (also used as the Gemini structured-output schema)
# ---------------------------------------------------------------------------

class EvidenceResult(BaseModel):
    """A single evidence evaluation for one requirement against one CV."""
    status: EvidenceStatus = Field(
        ...,
        description="One of: Found, Unclear, No evidence found in CV"
    )
    excerpt: str = Field(
        default="",
        description="Exact verbatim text from the CV that supports this evaluation. "
                    "Empty when status is 'No evidence found in CV'."
    )
    source_location: str = Field(
        default="",
        description="Section header and page marker from the CV, e.g. 'Projects · p.2'. "
                    "Empty when status is 'No evidence found in CV'."
    )
    explanation: str = Field(
        ...,
        description="Plain-language explanation of why this status was assigned. "
                    "If evidence is missing, explain that this means the CV text does not "
                    "mention it — it is NOT proof the candidate lacks the skill."
    )
    suggested_question: str = Field(
        default="",
        description="A neutral, job-related follow-up interview question. "
                    "Should help the interviewer verify or explore this area."
    )
    source_label: str = Field(
        default="Gemini AI",
        description="Label identifying the source of this analysis: 'Gemini AI' or 'Demo Fallback'"
    )


class EvaluateResponse(BaseModel):
    """Full response for POST /api/evaluate."""
    candidate_id: str
    candidate_name: str
    requirement_id: str
    requirement_label: str
    evidence: EvidenceResult
    citation_verified: bool = Field(
        default=False,
        description="True only if the excerpt was verified verbatim against the CV text"
    )
    is_fallback: bool = Field(
        default=False,
        description="True if a demo fallback was used instead of a live Gemini response"
    )


class CoverageSummary(BaseModel):
    """Evidence coverage summary for one candidate across all requirements."""
    candidate_id: str
    candidate_name: str
    total_requirements: int
    found_count: int
    unclear_count: int
    not_found_count: int
    coverage_percent: float = Field(
        ...,
        description="(found_count / total_requirements) × 100. "
                    "This is evidence coverage only, NOT a candidate-fit score."
    )
    details: list[EvidenceResult] = Field(default_factory=list)


class HandoverResponse(BaseModel):
    """Response for POST /api/handover."""
    success: bool
    message: str
    handover_packet: dict = Field(default_factory=dict)
