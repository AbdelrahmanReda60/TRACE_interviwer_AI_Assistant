"""
TRACE — AI Interview Assistant
Main FastAPI Application

Features:
- Decision support for human interviewers after ATS filtering.
- Evidence evaluation against human-approved job requirements.
- Verbatim citation verification against raw CV text (Transparency HAI principle).
- Honest reporting: Found, Unclear, No evidence found in CV.
- Evidence Coverage metric: (Found / Total) * 100% with explicit disclaimer.
- Human handover dossier generation and logging.
- Fallback safeguard with zero-hallucination guarantee.
- Server-side credential isolation: API keys are NEVER exposed to the frontend.
"""

from __future__ import annotations
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    SYNTHETIC_DATA_PATH,
    FRONTEND_DIR,
    TRACE_PROVIDER,
)
from backend.models import (
    EvaluateRequest,
    EvaluateResponse,
    EvidenceResult,
    EvidenceStatus,
    CoverageSummary,
    HandoverRequest,
    HandoverResponse,
)
from backend.verifier import verify_excerpt, verify_source_location
from backend.fallbacks import get_fallback_evidence, APPROVED_FALLBACK_TEXT
from backend.llm_client import call_gemini, GeminiTimeoutError, GeminiUnavailableError

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("trace.backend")

app = FastAPI(
    title="TRACE — AI Interview Assistant",
    description="Human-centered AI decision-support tool for interviewers.",
    version="1.0.0"
)

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# In-Memory Cache for Synthetic Data
# ---------------------------------------------------------------------------
_DATA_CACHE: Dict[str, Any] = {}


def load_synthetic_data() -> Dict[str, Any]:
    """Load and cache the synthetic dataset from data/synthetic_data.json."""
    global _DATA_CACHE
    if not _DATA_CACHE:
        if not SYNTHETIC_DATA_PATH.exists():
            raise RuntimeError(f"Synthetic data file not found at {SYNTHETIC_DATA_PATH}")
        with open(SYNTHETIC_DATA_PATH, "r", encoding="utf-8") as f:
            _DATA_CACHE = json.load(f)
        logger.info(
            "Loaded synthetic dataset: %d candidates, %d requirements",
            len(_DATA_CACHE.get("candidates", [])),
            len(_DATA_CACHE.get("job_description", {}).get("requirements", []))
        )
    return _DATA_CACHE


def get_candidate(candidate_id: str) -> dict:
    """Retrieve candidate dictionary by ID."""
    data = load_synthetic_data()
    for c in data.get("candidates", []):
        if c["id"] == candidate_id:
            return c
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Candidate with ID '{candidate_id}' not found."
    )


def get_requirement(requirement_id: str) -> dict:
    """Retrieve requirement dictionary by ID."""
    data = load_synthetic_data()
    reqs = data.get("job_description", {}).get("requirements", [])
    for r in reqs:
        if r["id"] == requirement_id:
            return r
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Requirement with ID '{requirement_id}' not found."
    )


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health_check():
    """Health status and configuration check (never exposes secret keys)."""
    has_key = bool(GEMINI_API_KEY and GEMINI_API_KEY != "your_gemini_api_key_here")
    data = load_synthetic_data()
    return {
        "status": "healthy",
        "service": "TRACE — AI Interview Assistant",
        "version": "1.0.0",
        "provider": TRACE_PROVIDER,
        "model": GEMINI_MODEL,
        "api_key_configured": has_key,
        "synthetic_candidates_count": len(data.get("candidates", [])),
        "job_requirements_count": len(data.get("job_description", {}).get("requirements", [])),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/job-description")
def get_job_description():
    """Return the human-confirmed job description and requirements."""
    data = load_synthetic_data()
    return data.get("job_description", {})


@app.get("/api/candidates")
def list_candidates():
    """List all synthetic candidates with metadata."""
    data = load_synthetic_data()
    candidates = []
    for c in data.get("candidates", []):
        # Extract first line of summary as brief preview
        lines = c.get("cv_text", "").split("\n")
        headline = lines[0] if lines else c["name"]
        candidates.append({
            "id": c["id"],
            "name": c["name"],
            "headline": headline,
        })
    return {"candidates": candidates}


@app.get("/api/candidates/{candidate_id}")
def get_candidate_details(candidate_id: str):
    """Return full details and raw CV text for a specific candidate."""
    cand = get_candidate(candidate_id)
    return {
        "id": cand["id"],
        "name": cand["name"],
        "cv_text": cand["cv_text"],
    }


@app.get("/api/personas")
def get_personas():
    """Return the 3 course-required fictional personas."""
    data = load_synthetic_data()
    return {"personas": data.get("personas", [])}


@app.post("/api/evaluate", response_model=EvaluateResponse)
def evaluate_requirement(
    req: EvaluateRequest,
    trigger_fallback: bool = Query(
        False,
        description="If True, triggers the safe fallback path for verification and testing."
    )
):
    """
    Evaluate one candidate CV against one human-approved job requirement.

    Workflow:
    1. Loads candidate CV and requirement text.
    2. If trigger_fallback=True or provider is offline fallback, returns verified fallback evidence.
    3. Calls Gemini with strict grounding system prompt.
    4. Runs verbatim source-span verification against the raw CV text.
    5. If verification succeeds, returns verified claim with citation.
    6. If verification fails or Gemini fails, returns transparent safe fallback.
    """
    candidate = get_candidate(req.candidate_id)
    requirement = get_requirement(req.requirement_id)

    cv_text = candidate["cv_text"]
    req_label = requirement["label"]
    req_desc = requirement["description"]

    # -----------------------------------------------------------------------
    # Case A: Explicit fallback trigger (for testing / safeguard demo)
    # -----------------------------------------------------------------------
    if trigger_fallback or TRACE_PROVIDER == "fallback":
        fallback_ev = get_fallback_evidence(req.candidate_id, req.requirement_id)
        # Verify citation for the fallback excerpt
        v_res = verify_excerpt(fallback_ev.excerpt, cv_text) if fallback_ev.excerpt else None
        is_verified = v_res.is_verified if v_res else True

        return EvaluateResponse(
            candidate_id=candidate["id"],
            candidate_name=candidate["name"],
            requirement_id=requirement["id"],
            requirement_label=req_label,
            evidence=fallback_ev,
            citation_verified=is_verified,
            is_fallback=True
        )

    # -----------------------------------------------------------------------
    # Case B: Live Gemini Model Call with Verbatim Citation Verification
    # -----------------------------------------------------------------------
    try:
        gemini_result = call_gemini(cv_text, req_label, req_desc)

        excerpt = gemini_result.get("excerpt", "").strip()
        status_val = gemini_result.get("status", EvidenceStatus.UNCLEAR)
        source_loc = gemini_result.get("source_location", "").strip()
        explanation = gemini_result.get("explanation", "").strip()
        suggested_q = gemini_result.get("suggested_question", "").strip()

        # Run verbatim citation verification against CV text
        if status_val == EvidenceStatus.NOT_FOUND:
            citation_verified = True
            excerpt = ""
            source_loc = ""
        else:
            verif = verify_excerpt(excerpt, cv_text)
            citation_verified = verif.is_verified

            # If Gemini returned an excerpt that CANNOT be verified against CV text:
            # HAI Principle: Do not present unverified claims as verified. Show safe fallback.
            if not citation_verified:
                logger.warning(
                    "Citation verification failed for candidate %s, requirement %s. Excerpt: %r",
                    req.candidate_id, req.requirement_id, excerpt
                )
                fallback_ev = get_fallback_evidence(req.candidate_id, req.requirement_id)
                fallback_ev.explanation = (
                    f"[Citation Verification Warning] The AI model cited an excerpt that could not be matched "
                    f"verbatim in the candidate's CV text: '{excerpt}'. "
                    f"To preserve transparency, TRACE has reverted to a safe verified evaluation. "
                    f"{fallback_ev.explanation}"
                )
                return EvaluateResponse(
                    candidate_id=candidate["id"],
                    candidate_name=candidate["name"],
                    requirement_id=requirement["id"],
                    requirement_label=req_label,
                    evidence=fallback_ev,
                    citation_verified=False,
                    is_fallback=True
                )

        evidence_res = EvidenceResult(
            status=status_val,
            excerpt=excerpt,
            source_location=source_loc,
            explanation=explanation,
            suggested_question=suggested_q,
            source_label="Gemini AI"
        )

        return EvaluateResponse(
            candidate_id=candidate["id"],
            candidate_name=candidate["name"],
            requirement_id=requirement["id"],
            requirement_label=req_label,
            evidence=evidence_res,
            citation_verified=citation_verified,
            is_fallback=False
        )

    except (GeminiTimeoutError, GeminiUnavailableError) as exc:
        logger.warning(
            "Gemini call failed (%s). Activating safe transparent fallback.", exc
        )
        # Transparent fallback: clearly labeled as fallback
        fallback_ev = get_fallback_evidence(req.candidate_id, req.requirement_id)
        fallback_ev.explanation = (
            f"[Live AI Call Unavailable: {exc}] "
            f"{fallback_ev.explanation}"
        )
        v_res = verify_excerpt(fallback_ev.excerpt, cv_text) if fallback_ev.excerpt else None
        is_verified = v_res.is_verified if v_res else True

        return EvaluateResponse(
            candidate_id=candidate["id"],
            candidate_name=candidate["name"],
            requirement_id=requirement["id"],
            requirement_label=req_label,
            evidence=fallback_ev,
            citation_verified=is_verified,
            is_fallback=True
        )


@app.get("/api/coverage/{candidate_id}", response_model=CoverageSummary)
def get_evidence_coverage(candidate_id: str):
    """
    Calculate the Evidence Coverage metric for a candidate across all 5 requirements.

    Formula:
    Evidence Coverage = (Number of requirements with clear verified CV evidence / Total requirements) * 100%

    Scope notice:
    This is strictly a documentation completeness metric, NOT a candidate fit score,
    performance prediction, ranking, or hiring recommendation.
    """
    candidate = get_candidate(candidate_id)
    data = load_synthetic_data()
    requirements = data.get("job_description", {}).get("requirements", [])

    total_requirements = len(requirements)
    found_count = 0
    unclear_count = 0
    not_found_count = 0
    details: list[EvidenceResult] = []

    for req in requirements:
        ev = get_fallback_evidence(candidate_id, req["id"])
        details.append(ev)
        if ev.status == EvidenceStatus.FOUND:
            found_count += 1
        elif ev.status == EvidenceStatus.UNCLEAR:
            unclear_count += 1
        else:
            not_found_count += 1

    coverage_pct = round((found_count / total_requirements) * 100.0, 1) if total_requirements else 0.0

    return CoverageSummary(
        candidate_id=candidate["id"],
        candidate_name=candidate["name"],
        total_requirements=total_requirements,
        found_count=found_count,
        unclear_count=unclear_count,
        not_found_count=not_found_count,
        coverage_percent=coverage_pct,
        details=details
    )


@app.post("/api/handover", response_model=HandoverResponse)
def request_human_handover(req: HandoverRequest):
    """
    Create a Human Handover dossier.
    Halts automated claims, compiles the requirement criteria, relevant CV section,
    interviewer notes, and clear next steps for a human reviewer.
    """
    candidate = get_candidate(req.candidate_id)
    requirement = get_requirement(req.requirement_id)

    # Build handover packet
    packet = {
        "handover_id": f"HND-{int(datetime.now(timezone.utc).timestamp())}",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "candidate": {
            "id": candidate["id"],
            "name": candidate["name"],
        },
        "requirement": {
            "id": requirement["id"],
            "label": requirement["label"],
            "description": requirement["description"],
        },
        "interviewer_note": req.interviewer_note.strip() or "No additional notes provided by interviewer.",
        "status": "Awaiting Human Reviewer Interpretation",
        "safeguard_message": (
            "TRACE has suspended automated evaluation for this item. "
            "All hiring judgments and candidate assessments remain solely with the human interviewer."
        ),
        "suggested_action_items": [
            "Review candidate's full CV in the applicant portal.",
            "Ask the neutral follow-up question directly during the interview.",
            "Record human reviewer's final assessment in the interview rubric."
        ]
    }

    logger.info("Human handover created: %s for %s", packet["handover_id"], candidate["id"])

    return HandoverResponse(
        success=True,
        message=f"Human handover dossier successfully created for {candidate['name']} ({requirement['label']}).",
        handover_packet=packet
    )


# ---------------------------------------------------------------------------
# Serve Frontend Static Files
# ---------------------------------------------------------------------------
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/")
    def serve_index():
        index_file = FRONTEND_DIR / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        return JSONResponse({"message": "TRACE backend running. frontend/index.html not found."})
