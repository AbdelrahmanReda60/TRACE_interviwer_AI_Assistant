"""Citation verification and server-derived source locations (Transparency principle)."""

from __future__ import annotations

import json

from backend import config
from backend.analysis import compute_coverage
from backend.documents import extract_document
from backend.fallbacks import make_fallback_result
from backend.models import CitationCheck, EvidenceStatus, Provider, Requirement, RequirementResult
from backend.verifier import find_excerpt, normalize_text, verify_excerpt
from tests.helpers import SAMPLE_CV, VERBATIM_LINE_5, make_docx, make_text_pdf

REFERENCE_LABELS = config.PROJECT_ROOT / "data" / "demo" / "reference_labels.json"


def test_verbatim_quote_is_verified_with_original_offsets():
    match = find_excerpt(VERBATIM_LINE_5, SAMPLE_CV)
    assert match.verified and match.reason == "verified"
    assert SAMPLE_CV[match.start:match.end] == VERBATIM_LINE_5.rstrip(".")


def test_formatting_differences_do_not_break_verification():
    source = "Led the “Atlas” migration —\nmoving 40 services to   Kubernetes."
    assert find_excerpt('Led the "Atlas" migration - moving 40 services to Kubernetes', source).verified
    assert find_excerpt("LED THE “ATLAS” MIGRATION", source).verified
    assert find_excerpt("- moving 40 services to kubernetes.", source).verified  # bullet/edge punctuation
    assert find_excerpt("ﬁxed ﬂaky tests", "Fixed flaky tests in CI").verified  # ligatures


def test_paraphrases_gaps_and_inventions_fail():
    assert not find_excerpt("Built Python pipelines using FastAPI", SAMPLE_CV).verified  # paraphrase
    assert not find_excerpt("Built Python data pipelines ... Marigold-7 project", SAMPLE_CV).verified  # gap
    assert find_excerpt("Architected a Kubernetes cluster on AWS", SAMPLE_CV).reason == "not_found"


def test_short_and_empty_quotes_are_not_evidence():
    assert find_excerpt("Python", SAMPLE_CV).reason == "too_short"
    assert find_excerpt("  ", SAMPLE_CV).reason == "empty"
    assert verify_excerpt("", SAMPLE_CV).is_verified is False


def test_normalize_text_collapses_whitespace_and_case():
    assert normalize_text("  Hello\n\n  WORLD\t— ok ") == "hello world - ok"


# ---------------------------------------------------------------------------
# Locations are derived by TRACE from the match, per file type
# ---------------------------------------------------------------------------


def _locate(doc, excerpt):
    match = find_excerpt(excerpt, doc.text)
    assert match.verified, excerpt
    return doc.location_for(match.start, match.end)


def test_txt_locations_are_line_numbers():
    doc = extract_document("cv.txt", SAMPLE_CV.encode())
    assert _locate(doc, VERBATIM_LINE_5).label == "Line 5"
    spanning = _locate(doc, "for the Marigold-7 project. Facilitated fortnightly retrospectives")
    assert (spanning.label, spanning.start, spanning.end) == ("Lines 5–6", 5, 6)


def test_pdf_locations_are_page_numbers():
    pdf = make_text_pdf(["Summary\nPython developer with five years of experience.",
                         "Projects\nDeployed services to AWS using Terraform modules."])
    doc = extract_document("cv.pdf", pdf)
    location = _locate(doc, "Deployed services to AWS using Terraform")
    assert (location.kind, location.label, location.start) == ("page", "Page 2", 2)


def test_docx_locations_are_paragraphs_with_heading_when_styled():
    data = make_docx([("Experience", "Heading 1"), ("Built REST APIs in Python for a logistics startup.", None)])
    doc = extract_document("cv.docx", data)
    location = _locate(doc, "Built REST APIs in Python")
    assert location.label == "Paragraph 2 · under “Experience”"
    assert location.heading == "Experience"


# ---------------------------------------------------------------------------
# Synthetic reference labels (test-only data, formerly the fallbacks.py lookup table)
# ---------------------------------------------------------------------------


def _reference():
    return json.loads(REFERENCE_LABELS.read_text(encoding="utf-8"))


def test_reference_labels_are_clearly_marked_and_quote_the_synthetic_cvs_verbatim():
    ref = _reference()
    assert "used only by automated tests" in ref["_notice"].lower()
    cvs = {c["id"]: c["cv_text"] for c in json.loads(config.SYNTHETIC_DATA_PATH.read_text(encoding="utf-8"))["candidates"]}
    assert len(ref["labels"]) == 30
    for label in ref["labels"]:
        if label["excerpt"]:
            assert verify_excerpt(label["excerpt"], cvs[label["candidate_id"]]).is_verified, label


def _result_from_label(label: dict) -> RequirementResult:
    req = Requirement(id=label["requirement_id"], label=label["requirement_id"])
    if label["status"] == "not_found":
        base = make_fallback_result(req, "offline_mode")
        return base.model_copy(update={"status": EvidenceStatus.NOT_FOUND})
    return RequirementResult(
        requirement_id=req.id, requirement_label=req.label, status=EvidenceStatus(label["status"]),
        excerpt=label["excerpt"], explanation="reference", explanation_source="gemini", provider=Provider.GEMINI,
        citation_verified=True, citation_check=CitationCheck.VERIFIED, citation_note="",
    )


def test_coverage_formula_on_reference_labels():
    """Old coursework expectations: C-01 80 %, C-05 100 %, C-06 20 % (1 found, 2 unclear, 2 not found)."""
    labels = _reference()["labels"]

    def coverage(cid):
        return compute_coverage([_result_from_label(l) for l in labels if l["candidate_id"] == cid])

    assert (coverage("C-01").found, coverage("C-01").percent) == (4, 80.0)
    assert coverage("C-05").percent == 100.0
    c06 = coverage("C-06")
    assert (c06.found, c06.unclear, c06.not_found, c06.percent) == (1, 2, 2, 20.0)


def test_needs_review_items_count_as_not_covered():
    reqs = [Requirement(id=f"r{i}", label=f"R{i}") for i in range(4)]
    items = [make_fallback_result(r, "gemini_timeout") for r in reqs]
    summary = compute_coverage(items)
    assert (summary.needs_review, summary.found, summary.percent) == (4, 0, 0.0)
    assert "not a ranking" in summary.scope_note and "not a hiring recommendation" in summary.scope_note
