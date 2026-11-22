"""
TRACE — Automated Test Suite
Tests backend endpoints, citation verifier, fallback safeguard,
evidence coverage calculation, and human handover dossier generation.
"""

import pytest
from fastapi.testclient import TestClient
from backend.main import app, load_synthetic_data
from backend.verifier import verify_excerpt, verify_source_location, normalize_text
from backend.models import EvidenceStatus

client = TestClient(app)


# ---------------------------------------------------------------------------
# 1. Health and Configuration Tests
# ---------------------------------------------------------------------------

def test_health_check():
    """Verify /api/health returns healthy status, model info, and synthetic counts."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "TRACE — AI Interview Assistant"
    assert data["synthetic_candidates_count"] == 6
    assert data["job_requirements_count"] == 5
    assert data["api_key_configured"] is True


def test_job_description_endpoint():
    """Verify /api/job-description returns confirmed requirements."""
    response = client.get("/api/job-description")
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Junior Software Developer"
    assert data["company"] == "NovaTech Solutions"
    assert len(data["requirements"]) == 5
    req_ids = [r["id"] for r in data["requirements"]]
    assert "req-python" in req_ids
    assert "req-testing" in req_ids
    assert "req-cloud" in req_ids


def test_candidates_list():
    """Verify /api/candidates returns all 6 synthetic candidates."""
    response = client.get("/api/candidates")
    assert response.status_code == 200
    data = response.json()
    assert len(data["candidates"]) == 6
    cand_ids = [c["id"] for c in data["candidates"]]
    assert cand_ids == ["C-01", "C-02", "C-03", "C-04", "C-05", "C-06"]


def test_candidate_details():
    """Verify /api/candidates/{id} returns raw CV text with section markers."""
    response = client.get("/api/candidates/C-01")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Amira Hassan"
    assert "Summary · p.1" in data["cv_text"]
    assert "Experience · p.1" in data["cv_text"]


def test_personas_endpoint():
    """Verify /api/personas returns the 3 agreed course personas."""
    response = client.get("/api/personas")
    assert response.status_code == 200
    data = response.json()
    assert len(data["personas"]) == 3
    names = [p["name"] for p in data["personas"]]
    assert "Noor" in names
    assert "David" in names
    assert "Priya" in names
    # Verify David's accessibility need is deuteranopia
    david = next(p for p in data["personas"] if p["name"] == "David")
    assert "deuteranopia" in david["accessibility_need"].lower()


# ---------------------------------------------------------------------------
# 2. Citation Verifier Tests (HAI Transparency Principle)
# ---------------------------------------------------------------------------

def test_verify_excerpt_verbatim_match():
    """Test that a verbatim quote from C-01's CV passes citation verification."""
    data = load_synthetic_data()
    c1 = next(c for c in data["candidates"] if c["id"] == "C-01")
    quote = "Built and maintained Python scripts for automated data extraction from vendor APIs, processing approximately 12,000 records daily"

    result = verify_excerpt(quote, c1["cv_text"])
    assert result.is_verified is True
    assert "Citation verified" in result.explanation


def test_verify_excerpt_hallucination_fails():
    """Test that an invented quote NOT in the CV fails citation verification."""
    data = load_synthetic_data()
    c1 = next(c for c in data["candidates"] if c["id"] == "C-01")
    fake_quote = "Architected a Kubernetes cluster on AWS for real-time payments"

    result = verify_excerpt(fake_quote, c1["cv_text"])
    assert result.is_verified is False
    assert "FAILED" in result.explanation or "not found" in result.explanation.lower()


def test_verify_excerpt_empty_fails():
    """Test that an empty excerpt returns is_verified=False."""
    result = verify_excerpt("", "Some CV text here")
    assert result.is_verified is False


def test_verify_source_location():
    """Test verifying section headers like 'Experience · p.1' in CV text."""
    cv_text = "Summary · p.1\nSome text\nExperience · p.1\nBuilt APIs"
    assert verify_source_location("Experience · p.1", cv_text) is True
    assert verify_source_location("Experience", cv_text) is True
    assert verify_source_location("NonExistentSection · p.9", cv_text) is False


# ---------------------------------------------------------------------------
# 3. Evidence Evaluation and Fallback Tests
# ---------------------------------------------------------------------------

def test_evaluate_fallback_trigger():
    """Test POST /api/evaluate with trigger_fallback=True returns transparent safe fallback."""
    payload = {"candidate_id": "C-01", "requirement_id": "req-python"}
    response = client.post("/api/evaluate?trigger_fallback=true", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["candidate_id"] == "C-01"
    assert data["requirement_id"] == "req-python"
    assert data["is_fallback"] is True
    assert data["citation_verified"] is True
    assert data["evidence"]["status"] == "Found"
    assert len(data["evidence"]["excerpt"]) > 0


def test_evaluate_missing_evidence_honesty():
    """Test that missing evidence (C-01 cloud requirement) does NOT treat missing text as proof of lacking skill."""
    payload = {"candidate_id": "C-01", "requirement_id": "req-cloud"}
    response = client.post("/api/evaluate?trigger_fallback=true", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["evidence"]["status"] == "No evidence found in CV"
    assert data["evidence"]["excerpt"] == ""
    # Check that explanation explicitly mentions missing text is not proof of lack of skill
    assert "not proof" in data["evidence"]["explanation"].lower() or "missing" in data["evidence"]["explanation"].lower()


def test_evaluate_ambiguous_evidence():
    """Test that ambiguous evidence (C-02 teamwork) is reported as Unclear with explanation."""
    payload = {"candidate_id": "C-02", "requirement_id": "req-teamwork"}
    response = client.post("/api/evaluate?trigger_fallback=true", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["evidence"]["status"] == "Unclear"
    assert len(data["evidence"]["explanation"]) > 0


# ---------------------------------------------------------------------------
# 4. Evidence Coverage Metric Tests
# ---------------------------------------------------------------------------

def test_evidence_coverage_c01():
    """Verify C-01 coverage calculation: 4 found out of 5 = 80.0%."""
    response = client.get("/api/coverage/C-01")
    assert response.status_code == 200
    data = response.json()
    assert data["total_requirements"] == 5
    assert data["found_count"] == 4
    assert data["coverage_percent"] == 80.0


def test_evidence_coverage_c05():
    """Verify C-05 coverage calculation: 5 found out of 5 = 100.0%."""
    response = client.get("/api/coverage/C-05")
    assert response.status_code == 200
    data = response.json()
    assert data["found_count"] == 5
    assert data["coverage_percent"] == 100.0


def test_evidence_coverage_c06():
    """Verify C-06 coverage calculation: 1 found, 2 unclear, 2 not found = 20.0%."""
    response = client.get("/api/coverage/C-06")
    assert response.status_code == 200
    data = response.json()
    assert data["found_count"] == 1
    assert data["unclear_count"] == 2
    assert data["not_found_count"] == 2
    assert data["coverage_percent"] == 20.0


# ---------------------------------------------------------------------------
# 5. Human Handover Endpoint Tests
# ---------------------------------------------------------------------------

def test_human_handover():
    """Verify POST /api/handover compiles a complete handover packet."""
    payload = {
        "candidate_id": "C-02",
        "requirement_id": "req-teamwork",
        "interviewer_note": "Candidate mentioned leadership reports but not daily team stand-ups."
    }
    response = client.post("/api/handover", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "handover_packet" in data
    packet = data["handover_packet"]
    assert packet["candidate"]["id"] == "C-02"
    assert packet["requirement"]["id"] == "req-teamwork"
    assert "Candidate mentioned leadership" in packet["interviewer_note"]
    assert "human" in packet["safeguard_message"].lower()
    assert len(packet["suggested_action_items"]) >= 2


# ---------------------------------------------------------------------------
# 6. Live Gemini API End-to-End Test (Authenticated)
# ---------------------------------------------------------------------------

def test_live_gemini_call():
    """Verify a live Gemini API call evaluates C-01 on req-python and verifies citation."""
    payload = {"candidate_id": "C-01", "requirement_id": "req-python"}
    response = client.post("/api/evaluate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["candidate_id"] == "C-01"
    assert data["requirement_id"] == "req-python"
    assert data["evidence"]["status"] in ("Found", "Unclear")
    # If the live call succeeded without fallback:
    if not data["is_fallback"]:
        assert data["citation_verified"] is True
        assert data["evidence"]["source_label"] == "Gemini AI"
