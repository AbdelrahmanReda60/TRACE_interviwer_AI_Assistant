"""
Opt-in live test against the real Gemini API, using FICTIONAL demo data only.

    TRACE_LIVE_TESTS=1 python -m pytest tests/test_live_gemini.py -v      (macOS/Linux)
    $env:TRACE_LIVE_TESTS="1"; python -m pytest tests/test_live_gemini.py -v   (PowerShell)

Skipped by default so the normal suite is deterministic and sends nothing over the network.
Gemini can be temporarily unavailable; in that case the test checks that the result is
honestly labelled as a fallback instead of failing.
"""

from __future__ import annotations

import os

import pytest

from backend import config

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.environ.get("TRACE_LIVE_TESTS") != "1", reason="live Gemini test is opt-in (TRACE_LIVE_TESTS=1)"),
]


def test_live_gemini_review_of_a_synthetic_cv(client):
    if not config.gemini_configured():
        pytest.skip("GEMINI_API_KEY is not configured on this machine")
    demo = client.post("/api/demo/load").json()
    doc = demo["documents"][0]  # C-01, fictional
    review = client.post("/api/analyze", json={"job": demo["job"], "document_id": doc["document_id"]}).json()
    prov = review["provenance"]
    assert prov["gemini_called"] is True
    if not prov["gemini_succeeded"]:
        assert prov["provider_summary"] == "fallback" and prov["fallback_reason"]["code"].startswith(("gemini_", "invalid_"))
        pytest.skip(f"Gemini unavailable during this run ({prov['fallback_reason']['code']}); fallback was labelled correctly")
    assert prov["model"] == config.GEMINI_MODEL
    for item in review["items"]:
        if item["provider"] == "gemini" and item["status"] in ("found", "unclear"):
            assert item["citation_verified"] is True and item["location"]["label"].startswith("Line")
        if item["provider"] == "fallback":
            assert item["model"] is None and item["status"] == "needs_review"
