"""API-level behaviour: health, user-defined requirements, safe errors, handover, headers."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend import config
from tests.helpers import FAKE_KEY, upload_one


def test_health_reports_configuration_without_secrets(client, monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", FAKE_KEY)
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["ai"]["gemini_configured"] is True
    assert data["ai"]["called_from"].startswith("POST /api/analyze")
    assert data["limits"]["allowed_extensions"] == [".docx", ".pdf", ".txt"]
    assert data["limits"]["max_file_mb"] == config.MAX_FILE_MB
    assert data["privacy"]["files_written_to_disk"] is False
    assert FAKE_KEY not in response.text


def test_health_shows_gemini_not_configured(client):
    assert client.get("/api/health").json()["ai"]["gemini_configured"] is False


def test_security_headers_restrict_browser_connections_to_this_server(client):
    response = client.get("/api/health")
    csp = response.headers["content-security-policy"]
    assert "connect-src 'self'" in csp and "default-src 'self'" in csp
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cache-control"] == "no-store"


# ---------------------------------------------------------------------------
# User-defined job requirements
# ---------------------------------------------------------------------------


def _analyze_raw(client, job, document_id="doc_missing"):
    return client.post("/api/analyze", json={"job": job, "document_id": document_id})


def test_user_defined_requirements_are_used_as_written(client):
    doc = upload_one(client)
    job = {"title": "Data Analyst", "requirements": [
        {"id": "r-sql", "label": "SQL reporting", "description": "Writes SQL for dashboards"},
        {"id": "r-viz", "label": "Data visualisation"},
    ]}
    review = _analyze_raw(client, job, doc["document_id"]).json()
    assert review["job_title"] == "Data Analyst"
    assert [(i["requirement_id"], i["requirement_label"]) for i in review["items"]] == [
        ("r-sql", "SQL reporting"), ("r-viz", "Data visualisation")]
    assert review["coverage"]["total_requirements"] == 2
    assert "“SQL reporting”" in review["items"][0]["suggested_question"]


def test_requirement_validation_errors_are_clear_and_do_not_echo_input(client):
    doc = upload_one(client)
    cases = [
        {"title": "", "requirements": [{"id": "a", "label": "Python"}]},
        {"title": "Dev", "requirements": []},
        {"title": "Dev", "requirements": [{"id": f"r{i}", "label": f"Req {i}"} for i in range(config.MAX_REQUIREMENTS + 1)]},
        {"title": "Dev", "requirements": [{"id": "a", "label": "Python"}, {"id": "b", "label": "python"}]},
        {"title": "Dev", "requirements": [{"id": "bad id!", "label": "UNIQUE-LABEL-7731"}]},
        {"title": "Dev", "requirements": [{"id": "a", "label": "   "}]},
    ]
    for job in cases:
        response = _analyze_raw(client, job, doc["document_id"])
        assert response.status_code == 422, job
        error = response.json()["error"]
        assert error["code"] == "invalid_request" and error["fields"]
    dup = _analyze_raw(client, cases[3], doc["document_id"]).json()["error"]["fields"]
    assert any("same name" in f["message"] for f in dup)
    assert "UNIQUE-LABEL-7731" not in _analyze_raw(client, cases[4], doc["document_id"]).text


def test_analyze_unknown_document_explains_recovery(client):
    response = _analyze_raw(client, {"title": "Dev", "requirements": [{"id": "a", "label": "Python"}]})
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "document_not_found" and "upload the file again" in error["recovery"]


def test_unexpected_server_errors_are_generic(monkeypatch):
    import backend.main as main

    def boom(*_args, **_kwargs):
        raise ValueError("SECRET internal detail with CV text")

    monkeypatch.setattr(main, "analyze_document", boom)
    client = TestClient(main.app, raise_server_exceptions=False)
    doc = upload_one(client)
    response = client.post("/api/analyze", json={"job": {"title": "Dev", "requirements": [{"id": "a", "label": "P"}]},
                                                 "document_id": doc["document_id"]})
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "SECRET" not in response.text and "Traceback" not in response.text


# ---------------------------------------------------------------------------
# Coursework features kept from the previous version
# ---------------------------------------------------------------------------


def test_personas_endpoint_keeps_the_three_course_personas(client):
    personas = client.get("/api/personas").json()["personas"]
    assert [p["name"] for p in personas] == ["Noor", "David", "Priya"]
    david = next(p for p in personas if p["name"] == "David")
    assert "deuteranopia" in david["accessibility_need"].lower()


def test_human_handover_packet(client):
    response = client.post("/api/handover", json={
        "candidate_label": "Candidate A", "requirement_label": "Team collaboration", "status": "needs_review",
        "provider": "fallback", "fallback_reason_code": "gemini_timeout", "location_label": "",
        "interviewer_note": "Ask about stand-ups.",
    })
    assert response.status_code == 200
    packet = response.json()["handover_packet"]
    assert packet["handover_id"].startswith("HND-")
    assert packet["candidate"] == "Candidate A" and packet["requirement"] == "Team collaboration"
    assert packet["result_source"].startswith("TRACE fallback")
    assert packet["interviewer_note"] == "Ask about stand-ups."
    assert "human interviewer" in packet["safeguard_message"]
    assert packet["stored_on_server"] is False and len(packet["next_steps"]) >= 2


def test_demo_job_and_documents_are_labelled_synthetic(client):
    demo = client.post("/api/demo/load").json()
    assert "(synthetic demo)" in demo["job"]["title"]
    assert len(demo["job"]["requirements"]) == 5
    assert [d["filename"] for d in demo["documents"]] == [
        "C-01_Amira_Hassan_SYNTHETIC.txt", "C-02_Ben_Okafor_SYNTHETIC.txt", "C-06_Liam_Chen_SYNTHETIC.txt"]
