"""Test helpers: tiny in-memory PDF/DOCX builders and upload shortcuts (no fixtures on disk)."""

from __future__ import annotations

import io
import json

FAKE_KEY = "test-key-SECRET-0123456789"

# A fictional CV with unique marker phrases so tests can check where text travels.
SAMPLE_CV = (
    "Zelda Quorum-Fictional\n"
    "zelda.quorum@example.invalid | +44 7700 900123\n"
    "\n"
    "Experience\n"
    "Built Python data pipelines with FastAPI and pytest for the Marigold-7 project.\n"
    "Facilitated fortnightly retrospectives for a team of six engineers.\n"
    "\n"
    "Education\n"
    "BSc Computing, Example University\n"
)
VERBATIM_LINE_5 = "Built Python data pipelines with FastAPI and pytest for the Marigold-7 project."
VERBATIM_LINE_6 = "Facilitated fortnightly retrospectives for a team of six engineers."

JOB = {
    "title": "Junior Backend Developer",
    "requirements": [
        {"id": "req-python", "label": "Python programming", "description": "Writes Python code"},
        {"id": "req-team", "label": "Team collaboration", "description": ""},
        {"id": "req-cloud", "label": "Cloud platforms", "description": "AWS, GCP or Azure"},
    ],
}


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_text_pdf(pages: list[str]) -> bytes:
    """Build a minimal, valid PDF (Helvetica, WinAnsi) with one text block per page."""
    n = len(pages)
    page_nums = [4 + 2 * i for i in range(n)]
    bodies: list[bytes] = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{' '.join(f'{p} 0 R' for p in page_nums)}] /Count {n} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    for i, text in enumerate(pages):
        ops = ["BT", "/F1 10 Tf", "13 TL", "50 760 Td"]
        ops += [f"({_pdf_escape(line)}) Tj T*" for line in text.split("\n")]
        ops.append("ET")
        stream = "\n".join(ops).encode("cp1252")
        bodies.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {page_nums[i] + 1} 0 R >>".encode()
        )
        bodies.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for number, body in enumerate(bodies, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(bodies) + 1}\n".encode() + b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(bodies) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


def make_docx(blocks: list[tuple[str, str | None]], table_rows: list[list[str]] | None = None) -> bytes:
    """Build a DOCX: blocks are (text, style) e.g. ("Experience", "Heading 1"); optional table at the end."""
    import docx

    document = docx.Document()
    for text, style in blocks:
        document.add_paragraph(text, style=style) if style else document.add_paragraph(text)
    if table_rows:
        table = document.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r, row in enumerate(table_rows):
            for c, value in enumerate(row):
                table.cell(r, c).text = value
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def upload(client, *files: tuple[str, bytes]) -> dict:
    response = client.post(
        "/api/documents",
        files=[("files", (name, data, "application/octet-stream")) for name, data in files],
    )
    assert response.status_code == 200, response.text
    return response.json()


def upload_one(client, name: str = "zelda_cv.txt", data: bytes = SAMPLE_CV.encode("utf-8")) -> dict:
    body = upload(client, (name, data))
    assert body["rejected"] == [], body["rejected"]
    return body["accepted"][0]


def analyze(client, document_id: str, job: dict | None = None):
    return client.post("/api/analyze", json={"job": job or JOB, "document_id": document_id})


def gemini_items(*items: dict) -> str:
    return json.dumps({"items": list(items)})
