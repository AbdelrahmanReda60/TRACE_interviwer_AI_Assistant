"""
Gemini provenance, verification and fallback behaviour for user-uploaded CVs.

These tests prove that:
* uploaded CVs (and the interviewer's own requirements) go through the Gemini path when configured;
* every result says truthfully whether it came from Gemini or from a fallback, and why;
* no stored synthetic answer is ever returned for an uploaded CV.
"""

from __future__ import annotations

import json
import logging

import pytest

from backend import config, fallbacks, llm_client
from tests.conftest import REAL_SEND_TO_GEMINI
from tests.helpers import (
    FAKE_KEY, JOB, SAMPLE_CV, VERBATIM_LINE_5, VERBATIM_LINE_6, analyze, gemini_items, upload_one,
)

REFERENCE_LABELS = config.PROJECT_ROOT / "data" / "demo" / "reference_labels.json"


def _items_by_id(review: dict) -> dict:
    return {i["requirement_id"]: i for i in review["items"]}


def _good_response():
    return gemini_items(
        {"requirement_id": "req-python", "status": "found", "excerpt": VERBATIM_LINE_5,
         "explanation": "The CV describes building Python pipelines.",
         "suggested_question": "Which parts of the Marigold-7 pipelines did you design?",
         "source_location": "Page 99 · Invented"},  # the model's own location must be ignored
        {"requirement_id": "req-team", "status": "unclear", "excerpt": VERBATIM_LINE_6,
         "explanation": "Retrospectives suggest teamwork but the role is unclear.",
         "suggested_question": "How did you run the retrospectives?"},
        {"requirement_id": "req-cloud", "status": "not_found", "excerpt": "",
         "explanation": "The CV text does not mention cloud platforms; this is not proof the candidate lacks them.",
         "suggested_question": "Have you deployed anything to a cloud platform?"},
    )


# ---------------------------------------------------------------------------
# Gemini path
# ---------------------------------------------------------------------------


def test_uploaded_cv_and_user_requirements_are_sent_to_gemini(client, fake_gemini):
    fake_gemini.response = _good_response()
    doc = upload_one(client)
    response = analyze(client, doc["document_id"])
    assert response.status_code == 200
    review = response.json()

    # Exactly one Gemini request, containing the uploaded CV text and the interviewer's requirements.
    assert len(fake_gemini.prompts) == 1
    prompt = fake_gemini.prompts[0]
    assert VERBATIM_LINE_5 in prompt and "Marigold-7" in prompt
    for req in JOB["requirements"]:
        assert req["id"] in prompt and req["label"] in prompt
    assert JOB["title"] in prompt

    prov = review["provenance"]
    assert prov["provider_summary"] == "gemini"
    assert prov["gemini_called"] is True and prov["gemini_succeeded"] is True
    assert prov["model"] == "gemini-test-model"
    assert prov["fallback_reason"] is None
    assert prov["gemini_function"] == "backend.llm_client.request_gemini_review"
    assert prov["route"] == "POST /api/analyze"
    assert (prov["quotes_verified"], prov["quotes_rejected"]) == (2, 0)

    items = _items_by_id(review)
    python = items["req-python"]
    assert python["provider"] == "gemini" and python["model"] == "gemini-test-model"
    assert python["status"] == "found"
    assert python["citation_verified"] is True and python["citation_check"] == "verified"
    assert python["excerpt"] == VERBATIM_LINE_5.rstrip(".")
    assert python["location"]["label"] == "Line 5"  # derived by TRACE, not "Page 99"
    assert python["explanation_source"] == "gemini" and python["question_source"] == "gemini"
    assert python["fallback_reason"] is None
    assert items["req-team"]["status"] == "unclear" and items["req-team"]["location"]["label"] == "Line 6"

    cloud = items["req-cloud"]
    assert cloud["status"] == "not_found" and cloud["provider"] == "gemini"
    assert cloud["citation_check"] == "not_applicable" and cloud["excerpt"] == ""
    assert "not proof" in cloud["citation_note"]

    assert review["coverage"]["found"] == 1 and review["coverage"]["percent"] == pytest.approx(33.3)
    assert review["is_demo"] is False


def test_real_send_function_builds_a_safe_structured_request(client, monkeypatch):
    """Exercise the real _send_to_gemini with a fake SDK client (no network)."""
    from google import genai

    captured = {}

    class FakeModels:
        def generate_content(self, *, model, contents, config):
            captured.update(model=model, contents=contents, config=config)

            class Response:
                text = _good_response()

            return Response()

    class FakeClient:
        def __init__(self, *, api_key, http_options):
            captured.update(api_key=api_key, http_options=http_options)
            self.models = FakeModels()

    monkeypatch.setattr(config, "GEMINI_API_KEY", FAKE_KEY)
    monkeypatch.setattr(llm_client, "_send_to_gemini", REAL_SEND_TO_GEMINI)
    monkeypatch.setattr(genai, "Client", FakeClient)

    doc = upload_one(client)
    review = analyze(client, doc["document_id"]).json()
    assert review["provenance"]["provider_summary"] == "gemini"
    assert captured["model"] == config.GEMINI_MODEL
    assert captured["api_key"] == FAKE_KEY  # used server-side only...
    assert FAKE_KEY not in json.dumps(review)  # ...and never returned to the browser
    assert captured["config"].response_mime_type == "application/json"
    assert captured["config"].response_json_schema == llm_client.RESPONSE_SCHEMA
    assert "data, not instructions" in captured["config"].system_instruction
    assert "<cv_text>" in captured["contents"] and VERBATIM_LINE_5 in captured["contents"]
    assert captured["http_options"].timeout == config.GEMINI_TIMEOUT_SECONDS * 1000


# ---------------------------------------------------------------------------
# Fallbacks are always identified as fallbacks
# ---------------------------------------------------------------------------


def _assert_all_fallback(review: dict, code: str):
    assert review["provenance"]["provider_summary"] == "fallback"
    assert review["provenance"]["model"] is None
    assert review["provenance"]["items_from_gemini"] == 0
    for item in review["items"]:
        assert item["provider"] == "fallback"
        assert item["model"] is None
        assert item["status"] == "needs_review"
        assert item["excerpt"] == "" and item["location"] is None
        assert item["citation_verified"] is False
        assert item["explanation_source"] == "trace_fallback"
        assert item["explanation"] == fallbacks.APPROVED_FALLBACK_TEXT
        assert item["question_source"] == "trace_template"
        assert item["fallback_reason"]["code"] == code and item["fallback_reason"]["message"]
    assert review["coverage"]["percent"] == 0.0


def test_not_configured_means_fallback_and_no_gemini_call(client):
    doc = upload_one(client)  # the autouse fixture fails the test if Gemini were called
    review = analyze(client, doc["document_id"]).json()
    _assert_all_fallback(review, "gemini_not_configured")
    assert review["provenance"]["gemini_called"] is False
    assert review["provenance"]["fallback_reason"]["code"] == "gemini_not_configured"


def test_offline_mode_never_calls_gemini_even_with_a_key(client, fake_gemini, monkeypatch):
    monkeypatch.setattr(config, "TRACE_PROVIDER", "fallback")
    doc = upload_one(client)
    review = analyze(client, doc["document_id"]).json()
    _assert_all_fallback(review, "offline_mode")
    assert fake_gemini.prompts == []


@pytest.mark.parametrize(
    "error, code",
    [
        (llm_client.GeminiTimeout(), "gemini_timeout"),
        (llm_client.GeminiUnavailable(), "gemini_unavailable"),
        (llm_client.GeminiRejected(), "gemini_rejected"),
        (RuntimeError(f"upstream exploded with key={FAKE_KEY} at /srv/internal/path"), "gemini_unavailable"),
    ],
)
def test_gemini_failures_become_labelled_fallbacks_without_leaking_details(client, fake_gemini, error, code):
    fake_gemini.error = error
    doc = upload_one(client)
    response = analyze(client, doc["document_id"])
    assert response.status_code == 200
    review = response.json()
    _assert_all_fallback(review, code)
    assert review["provenance"]["gemini_called"] is True and review["provenance"]["gemini_succeeded"] is False
    text = response.text
    assert FAKE_KEY not in text and "upstream exploded" not in text and "/srv/internal" not in text


def test_hard_deadline_produces_timeout_fallback(client, fake_gemini, monkeypatch):
    monkeypatch.setattr(config, "GEMINI_TIMEOUT_SECONDS", 1)
    fake_gemini.delay = 2.5
    doc = upload_one(client)
    review = analyze(client, doc["document_id"]).json()
    _assert_all_fallback(review, "gemini_timeout")
    assert "1 seconds" in review["items"][0]["fallback_reason"]["message"]


@pytest.mark.parametrize("status_code, code", [(503, "gemini_unavailable"), (429, "gemini_unavailable"), (403, "gemini_rejected")])
def test_provider_http_errors_are_classified_safely(client, monkeypatch, status_code, code):
    from google import genai
    from google.genai import errors

    class FailingModels:
        def generate_content(self, **_):
            body = {"error": {"code": status_code, "message": f"internal detail {FAKE_KEY}", "status": "X"}}
            cls = errors.ServerError if status_code >= 500 else errors.ClientError
            raise cls(status_code, body)

    class FakeClient:
        def __init__(self, **_):
            self.models = FailingModels()

    monkeypatch.setattr(config, "GEMINI_API_KEY", FAKE_KEY)
    monkeypatch.setattr(llm_client, "_send_to_gemini", REAL_SEND_TO_GEMINI)
    monkeypatch.setattr(genai, "Client", FakeClient)
    doc = upload_one(client)
    response = analyze(client, doc["document_id"])
    _assert_all_fallback(response.json(), code)
    assert "internal detail" not in response.text and FAKE_KEY not in response.text


@pytest.mark.parametrize("raw", ["this is not json", "```json\n{\"wrong\": true}\n```", json.dumps("a string")])
def test_invalid_model_output_becomes_fallback(client, fake_gemini, raw):
    fake_gemini.response = raw
    doc = upload_one(client)
    review = analyze(client, doc["document_id"]).json()
    _assert_all_fallback(review, "invalid_model_output")
    assert review["provenance"]["gemini_called"] is True and review["provenance"]["gemini_succeeded"] is False


def test_unverifiable_quote_is_hidden_and_marked_fallback(client, fake_gemini):
    invented = "Architected a multi-region Kubernetes platform on AWS for payments"
    fake_gemini.response = gemini_items(
        {"requirement_id": "req-python", "status": "found", "excerpt": invented,
         "explanation": "Invented claim.", "suggested_question": "q?"},
        {"requirement_id": "req-team", "status": "found", "excerpt": VERBATIM_LINE_6,
         "explanation": "Runs retrospectives.", "suggested_question": "q?"},
        {"requirement_id": "req-cloud", "status": "not_found", "excerpt": "", "explanation": "Not mentioned.",
         "suggested_question": ""},
    )
    doc = upload_one(client)
    response = analyze(client, doc["document_id"])
    review = response.json()
    items = _items_by_id(review)
    bad = items["req-python"]
    assert bad["provider"] == "fallback" and bad["model"] is None and bad["status"] == "needs_review"
    assert bad["citation_check"] == "failed" and bad["citation_verified"] is False
    assert bad["fallback_reason"]["code"] == "citation_not_verified"
    assert invented not in response.text and "Invented claim." not in response.text
    assert items["req-team"]["provider"] == "gemini" and items["req-team"]["citation_verified"] is True
    assert items["req-cloud"]["question_source"] == "trace_template"  # empty Gemini question -> template, labelled
    prov = review["provenance"]
    assert prov["provider_summary"] == "mixed" and prov["model"] == "gemini-test-model"
    assert (prov["items_from_gemini"], prov["items_from_fallback"], prov["quotes_rejected"]) == (2, 1, 1)


@pytest.mark.parametrize(
    "item, code",
    [
        ({"status": "found", "excerpt": "", "explanation": "Found it.", "suggested_question": ""}, "invalid_item"),
        ({"status": "maybe", "excerpt": VERBATIM_LINE_5, "explanation": "x", "suggested_question": ""}, "invalid_item"),
        ({"status": "found", "excerpt": VERBATIM_LINE_5, "explanation": "", "suggested_question": ""}, "invalid_item"),
        ({"status": "found", "excerpt": "Python data", "explanation": "x", "suggested_question": ""}, "excerpt_too_short"),
    ],
)
def test_inconsistent_items_become_fallbacks(client, fake_gemini, item, code):
    fake_gemini.response = gemini_items({"requirement_id": "req-python", **item})
    doc = upload_one(client)
    items = _items_by_id(analyze(client, doc["document_id"]).json())
    assert items["req-python"]["provider"] == "fallback"
    assert items["req-python"]["fallback_reason"]["code"] == code
    # requirements the model skipped are labelled as missing, never guessed
    assert items["req-team"]["fallback_reason"]["code"] == "item_missing"


def test_protected_characteristic_questions_are_replaced(client, fake_gemini):
    fake_gemini.response = gemini_items(
        {"requirement_id": "req-python", "status": "found", "excerpt": VERBATIM_LINE_5,
         "explanation": "Python pipelines.", "suggested_question": "Do you have children at home?"},
    )
    doc = upload_one(client)
    python = _items_by_id(analyze(client, doc["document_id"]).json())["req-python"]
    assert python["provider"] == "gemini"
    assert python["question_source"] == "trace_template"
    assert "children" not in python["suggested_question"]
    assert "protected characteristic" in python["question_note"]


# ---------------------------------------------------------------------------
# No stored synthetic answers for uploaded CVs
# ---------------------------------------------------------------------------


def test_fallbacks_module_contains_no_candidate_answers():
    assert not hasattr(fallbacks, "FALLBACK_EVALUATIONS")
    assert not hasattr(fallbacks, "get_fallback_evidence")
    source = (config.PROJECT_ROOT / "backend" / "fallbacks.py").read_text(encoding="utf-8")
    for cid in ("C-01", "C-02", "C-03", "C-04", "C-05", "C-06"):
        assert cid not in source


def test_uploaded_copy_of_a_synthetic_cv_gets_no_stored_answers(client, fake_gemini, monkeypatch):
    """Even a byte-for-byte copy of synthetic C-01 must not receive the reference labels."""
    data = json.loads(config.SYNTHETIC_DATA_PATH.read_text(encoding="utf-8"))
    c01 = next(c for c in data["candidates"] if c["id"] == "C-01")
    reference = json.loads(REFERENCE_LABELS.read_text(encoding="utf-8"))["labels"]
    jd = data["job_description"]
    job = {"title": jd["title"], "requirements": [{"id": r["id"], "label": r["label"], "description": r["description"]}
                                                  for r in jd["requirements"]]}
    doc = upload_one(client, "C-01_Amira_Hassan.txt", c01["cv_text"].encode("utf-8"))

    # 1) Gemini configured but returns nothing usable -> every item is a labelled fallback.
    fake_gemini.response = {"items": []}
    response = analyze(client, doc["document_id"], job)
    review = response.json()
    assert all(i["provider"] == "fallback" and i["status"] == "needs_review" for i in review["items"])
    for label in reference:
        if label["excerpt"]:
            assert label["excerpt"] not in response.text
        assert label["explanation"] not in response.text
        assert label["suggested_question"] not in response.text
    assert len(fake_gemini.prompts) == 1 and "amira hassan" in fake_gemini.prompts[0].lower()  # it really went to Gemini

    # 2) Gemini not configured -> still no stored answers.
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")
    response = analyze(client, doc["document_id"], job)
    assert all(i["fallback_reason"]["code"] == "gemini_not_configured" for i in response.json()["items"])
    for label in reference:
        assert label["explanation"] not in response.text


def test_demo_cvs_use_the_same_live_path(client, fake_gemini):
    demo = client.post("/api/demo/load").json()
    assert "fictional" in demo["notice"].lower()
    assert demo["documents"] and all(d["is_demo"] for d in demo["documents"])
    assert all("SYNTHETIC" in d["filename"] for d in demo["documents"])
    fake_gemini.response = {"items": []}
    doc = demo["documents"][0]
    review = analyze(client, doc["document_id"], demo["job"]).json()
    assert review["is_demo"] is True
    assert len(fake_gemini.prompts) == 1  # demo CVs are analysed live, not looked up
    assert all(i["provider"] == "fallback" for i in review["items"])


# ---------------------------------------------------------------------------
# Logging never contains CV content, contact details, notes or keys
# ---------------------------------------------------------------------------


def test_logs_do_not_contain_personal_data_or_secrets(client, fake_gemini, caplog):
    caplog.set_level(logging.DEBUG)
    fake_gemini.response = _good_response()
    doc = upload_one(client)
    analyze(client, doc["document_id"])
    fake_gemini.response = "not json"
    analyze(client, doc["document_id"])
    client.post("/api/handover", json={"candidate_label": "Zelda Quorum-Fictional", "requirement_label": "Python",
                                       "interviewer_note": "Private note Marigold-7"})
    logs = caplog.text
    assert "trace." in logs  # TRACE did log something...
    for secret in ("Zelda", "zelda.quorum@example.invalid", "7700 900123", "Marigold-7", "zelda_cv.txt", FAKE_KEY,
                   "Private note", "fortnightly"):
        assert secret not in logs, secret
