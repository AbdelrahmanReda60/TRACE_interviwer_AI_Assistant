"""Upload validation, text extraction and in-memory storage."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from backend import config
from backend.documents import store
from tests.helpers import SAMPLE_CV, VERBATIM_LINE_5, make_docx, make_text_pdf, upload, upload_one


def _rejection(client, name: str, data: bytes) -> dict:
    body = upload(client, (name, data))
    assert body["accepted"] == []
    assert len(body["rejected"]) == 1
    rej = body["rejected"][0]
    assert rej["message"] and rej["recovery"], "every rejection must explain how to recover"
    return rej


# ---------------------------------------------------------------------------
# Successful extraction
# ---------------------------------------------------------------------------


def test_txt_upload_extracts_numbered_lines(client):
    doc = upload_one(client)
    assert doc["file_type"] == "txt"
    assert doc["segment_kind"] == "line"
    assert doc["segments"][4] == {
        "kind": "line", "index": 5, "label": "Line 5", "text": VERBATIM_LINE_5, "heading": None,
    }
    assert doc["segment_count"] == len(SAMPLE_CV.rstrip("\n").split("\n"))
    assert "line numbers" in doc["location_support"]
    assert doc["is_demo"] is False
    assert doc["expires_in_seconds"] > 0


def test_pdf_upload_extracts_text_per_page(client):
    pdf = make_text_pdf(["Summary\nPython developer with five years of experience.",
                         "Projects\nDeployed services to AWS using Terraform modules."])
    doc = upload_one(client, "cv.pdf", pdf)
    assert doc["file_type"] == "pdf"
    assert [s["label"] for s in doc["segments"]] == ["Page 1", "Page 2"]
    assert "Python developer with five years" in doc["segments"][0]["text"]
    assert "Deployed services to AWS" in doc["segments"][1]["text"]
    assert "page numbers" in doc["location_support"]


def test_docx_upload_extracts_paragraphs_headings_and_tables(client):
    data = make_docx(
        [("Experience", "Heading 1"), ("Built REST APIs in Python for a logistics startup.", None),
         ("Skills", "Heading 1"), ("Docker, Kubernetes and Google Cloud.", None)],
        table_rows=[["Certifications", "AWS Certified Cloud Practitioner"]],
    )
    doc = upload_one(client, "cv.docx", data)
    assert doc["file_type"] == "docx"
    texts = [s["text"] for s in doc["segments"]]
    assert texts[:4] == ["Experience", "Built REST APIs in Python for a logistics startup.", "Skills",
                         "Docker, Kubernetes and Google Cloud."]
    assert "AWS Certified Cloud Practitioner" in texts  # table cells are read
    assert doc["segments"][1]["heading"] == "Experience"
    assert doc["segments"][3]["heading"] == "Skills"
    assert "Page numbers depend on Word's layout" in doc["location_support"]


def test_mixed_batch_accepts_good_files_and_explains_bad_ones(client):
    body = upload(client, ("good.txt", SAMPLE_CV.encode()), ("bad.exe", b"MZ\x90\x00"), ("empty.txt", b""))
    assert [d["filename"] for d in body["accepted"]] == ["good.txt"]
    assert {r["filename"]: r["code"] for r in body["rejected"]} == {"bad.exe": "unsupported_type", "empty.txt": "empty_file"}


def test_filename_is_sanitised(client):
    from backend.documents import sanitize_filename

    assert upload_one(client, "../../etc/secret_cv.txt")["filename"] == "secret_cv.txt"
    assert sanitize_filename("C:\\Users\\someone\\cv.pdf") == "cv.pdf"
    assert sanitize_filename("bell\x07name.txt") == "bellname.txt"
    assert sanitize_filename("") == "unnamed file"
    assert len(sanitize_filename("a" * 300 + ".pdf")) == 120


# ---------------------------------------------------------------------------
# Rejections (the server never trusts the filename or the browser)
# ---------------------------------------------------------------------------


def test_rejects_unsupported_types(client):
    assert _rejection(client, "cv.exe", b"MZ")["code"] == "unsupported_type"
    old_doc = _rejection(client, "cv.doc", b"\xd0\xcf\x11\xe0rest")
    assert old_doc["code"] == "unsupported_type" and ".docx" in old_doc["recovery"]
    assert _rejection(client, "README", b"hello")["code"] == "unsupported_type"


def test_rejects_when_contents_do_not_match_extension(client):
    pdf = make_text_pdf(["Python developer with five years of experience in data work."])
    assert _rejection(client, "renamed.txt", pdf)["code"] == "content_mismatch"
    assert _rejection(client, "renamed.pdf", SAMPLE_CV.encode())["code"] == "content_mismatch"
    assert _rejection(client, "renamed.docx", SAMPLE_CV.encode())["code"] == "content_mismatch"


def test_rejects_zip_that_is_not_a_word_document(client):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("xl/workbook.xml", "<workbook/>")
    assert _rejection(client, "sheet.docx", buf.getvalue())["code"] == "not_docx"


def test_rejects_docx_that_expands_too_much(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_DOCX_UNCOMPRESSED_BYTES", 1000)
    data = make_docx([("Python developer " * 200, None)])
    assert _rejection(client, "big.docx", data)["code"] == "docx_too_large"


def test_rejects_empty_and_oversized_files(client, monkeypatch):
    assert _rejection(client, "empty.pdf", b"")["code"] == "empty_file"
    monkeypatch.setattr(config, "MAX_FILE_BYTES", 1000)
    assert _rejection(client, "large.txt", b"a" * 1001)["code"] == "file_too_large"


def test_rejects_binary_data_disguised_as_text(client):
    assert _rejection(client, "cv.txt", b"\x00\x01\x02binary\x00" * 20)["code"] == "binary_content"
    assert _rejection(client, "cv.txt", b"\x81\x82\x83 not utf-8 " * 10)["code"] == "unreadable_text"


def test_rejects_corrupt_and_textless_pdfs(client):
    assert _rejection(client, "broken.pdf", b"%PDF-1.4\nthis is not really a pdf")["code"] == "unreadable_pdf"
    blank = _rejection(client, "scan.pdf", make_text_pdf(["", ""]))
    assert blank["code"] == "no_text" and "OCR" in blank["recovery"]


def test_rejects_too_many_pages(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_PDF_PAGES", 2)
    pdf = make_text_pdf(["Python developer with experience."] * 3)
    assert _rejection(client, "long.pdf", pdf)["code"] == "too_many_pages"


def test_rejects_too_many_files_in_one_request(client):
    files = [("files", (f"cv{i}.txt", SAMPLE_CV.encode(), "text/plain")) for i in range(config.MAX_FILES_PER_UPLOAD + 1)]
    response = client.post("/api/documents", files=files)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "too_many_files"


def test_rejects_request_without_files(client):
    response = client.post("/api/documents", data={"note": "no files here"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "no_files"


def test_rejects_oversized_request_before_parsing(client, monkeypatch):
    import backend.main as main

    monkeypatch.setattr(main, "MAX_UPLOAD_REQUEST_BYTES", 500)
    response = client.post("/api/documents", files=[("files", ("cv.txt", b"x" * 2000, "text/plain"))])
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "upload_too_large"


def test_memory_store_limit(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_DOCUMENTS_IN_MEMORY", 1)
    upload_one(client)
    assert _rejection(client, "second.txt", SAMPLE_CV.encode())["code"] == "too_many_documents"


# ---------------------------------------------------------------------------
# Privacy: memory only, deletable, expiring, nothing written to disk
# ---------------------------------------------------------------------------


def test_delete_removes_document_from_memory(client):
    doc = upload_one(client)
    assert len(store) == 1
    assert client.delete(f"/api/documents/{doc['document_id']}").json()["deleted"] is True
    assert len(store) == 0
    response = client.post("/api/analyze", json={"job": {"title": "t", "requirements": [{"id": "a", "label": "b"}]},
                                                 "document_id": doc["document_id"]})
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "document_not_found" and "upload the file again" in error["recovery"]


def test_documents_expire(client, monkeypatch):
    doc = upload_one(client)
    monkeypatch.setattr(config, "DOCUMENT_TTL_SECONDS", -1)
    assert client.get(f"/api/documents/{doc['document_id']}").status_code == 404


def test_upload_and_analysis_write_no_files_to_the_project(client):
    root = Path(config.PROJECT_ROOT)
    skip = {".venv", ".pytest_cache", "__pycache__", "node_modules", "dist", ".git"}

    def snapshot():
        return {p for p in root.rglob("*") if p.is_file() and not (set(p.relative_to(root).parts) & skip)}

    before = snapshot()
    doc = upload_one(client, "cv.pdf", make_text_pdf(["Python developer with five years of experience."]))
    client.post("/api/analyze", json={"job": {"title": "t", "requirements": [{"id": "a", "label": "Python"}]},
                                      "document_id": doc["document_id"]})
    assert snapshot() == before
