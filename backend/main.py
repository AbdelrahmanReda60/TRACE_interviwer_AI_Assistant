"""
TRACE — AI Interview Assistant · FastAPI application.

Where AI is used: ONLY in ``POST /api/analyze``
    → backend/analysis.py::analyze_document
    → backend/llm_client.py::request_gemini_review   (builds the prompt)
    → backend/llm_client.py::_send_to_gemini         (the Gemini API call)
Every other route is deterministic and makes no model call.

Errors are returned as ``{"error": {"code", "message", "recovery"}}`` with plain-language,
non-sensitive text. Stack traces, exception messages, keys and provider details are never
sent to the browser.
"""

from __future__ import annotations

import logging
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

# Works whether uvicorn is started from the project root
# (``uvicorn backend.main:app``) or from inside backend/ (``uvicorn main:app``).
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend import config, demo
from backend.analysis import analyze_document
from backend.documents import DocumentRejected, extract_document, sanitize_filename, store
from backend.models import (
    AnalyzeRequest,
    CandidateReview,
    DocumentDetail,
    HandoverRequest,
    HandoverResponse,
    Provider,
    UploadRejection,
    UploadResponse,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
# Third-party request logs add noise (and request URLs); TRACE's own logs carry no CV content.
for _name in ("httpx", "httpx2", "httpcore", "google_genai"):
    logging.getLogger(_name).setLevel(logging.WARNING)
logger = logging.getLogger("trace.api")

app = FastAPI(
    title="TRACE — AI Interview Assistant",
    description="Evidence-review workbench for human interviewers. Gemini is called only by POST /api/analyze.",
    version=config.APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def revalidate_html(request: Request, call_next):
    """index.html must never be served from cache: it names the hashed JS/CSS
    assets, so a stale copy keeps the browser on an old frontend build.
    Hashed assets (different content-type) stay cacheable as before."""
    response = await call_next(request)
    if (response.headers.get("content-type") or "").startswith("text/html"):
        response.headers["cache-control"] = "no-cache"
    return response

# The browser may only talk to this server (connect-src 'self'): it cannot call Gemini directly.
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; "
    "connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)
_DOCS_PATHS = ("/docs", "/redoc", "/openapi.json")
MAX_UPLOAD_REQUEST_BYTES = config.MAX_FILES_PER_UPLOAD * config.MAX_FILE_BYTES + 1024 * 1024


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class TraceAPIError(Exception):
    def __init__(self, status: int, code: str, message: str, recovery: str = ""):
        super().__init__(code)
        self.status, self.code, self.message, self.recovery = status, code, message, recovery


def error_response(status: int, code: str, message: str, recovery: str = "", fields: list | None = None) -> JSONResponse:
    body: dict = {"error": {"code": code, "message": message, "recovery": recovery}}
    if fields:
        body["error"]["fields"] = fields
    return JSONResponse(status_code=status, content=body)


@app.exception_handler(TraceAPIError)
async def _trace_error(_: Request, exc: TraceAPIError):
    return error_response(exc.status, exc.code, exc.message, exc.recovery)


@app.exception_handler(RequestValidationError)
async def _validation_error(_: Request, exc: RequestValidationError):
    fields = []
    for err in exc.errors():
        loc = ".".join(str(p) for p in err.get("loc", ()) if p != "body")
        msg = str(err.get("msg", "Invalid value")).removeprefix("Value error, ")
        fields.append({"field": loc, "message": msg})  # input values are deliberately not echoed
    return error_response(
        422, "invalid_request", "Some of the information sent to TRACE is missing or invalid.",
        "Correct the fields listed below and try again.", fields,
    )


@app.exception_handler(StarletteHTTPException)
async def _http_error(_: Request, exc: StarletteHTTPException):
    message = "Not found." if exc.status_code == 404 else "The request could not be completed."
    return error_response(exc.status_code, f"http_{exc.status_code}", message)


@app.exception_handler(Exception)
async def _unexpected_error(request: Request, exc: Exception):
    logger.error("unexpected error on %s %s error_type=%s", request.method, request.url.path, type(exc).__name__)
    return error_response(
        500, "internal_error",
        "Something went wrong on the TRACE server. Technical details are not shown, to protect privacy.",
        "Try again. If it keeps happening, restart the backend and check its console output.",
    )


@app.middleware("http")
async def _security_middleware(request: Request, call_next):
    if request.method == "POST" and request.url.path == "/api/documents":
        length = request.headers.get("content-length", "")
        if length.isdigit() and int(length) > MAX_UPLOAD_REQUEST_BYTES:
            return error_response(
                413, "upload_too_large",
                f"The upload is too large. Each file may be at most {config.MAX_FILE_MB} MB, "
                f"and at most {config.MAX_FILES_PER_UPLOAD} files can be sent at once.",
                "Upload fewer or smaller files.",
            )
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("X-Frame-Options", "DENY")
    if not request.url.path.startswith(_DOCS_PATHS):
        response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


# ---------------------------------------------------------------------------
# Health & configuration (never exposes secrets)
# ---------------------------------------------------------------------------


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "TRACE — AI Interview Assistant",
        "version": config.APP_VERSION,
        "ai": {
            "provider_mode": config.TRACE_PROVIDER,
            "gemini_configured": config.gemini_configured(),
            "model": config.GEMINI_MODEL,
            "timeout_seconds": config.GEMINI_TIMEOUT_SECONDS,
            "called_from": "POST /api/analyze → backend.llm_client.request_gemini_review",
        },
        "limits": {
            "allowed_extensions": sorted(config.ALLOWED_EXTENSIONS),
            "max_file_mb": config.MAX_FILE_MB,
            "max_files_per_upload": config.MAX_FILES_PER_UPLOAD,
            "max_documents_in_memory": config.MAX_DOCUMENTS_IN_MEMORY,
            "max_pdf_pages": config.MAX_PDF_PAGES,
            "max_extracted_chars": config.MAX_EXTRACTED_CHARS,
            "max_requirements": config.MAX_REQUIREMENTS,
            "document_ttl_minutes": config.DOCUMENT_TTL_SECONDS // 60,
        },
        "privacy": {
            "files_written_to_disk": False,
            "retention": (
                f"Extracted text is held in server memory for up to {config.DOCUMENT_TTL_SECONDS // 60} minutes, "
                "until you remove it, or until the server restarts."
            ),
            "cv_text_sent_to": "Google Gemini API, from the TRACE server, only when Gemini is configured",
        },
        "demo_available": config.SYNTHETIC_DATA_PATH.exists(),
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


# ---------------------------------------------------------------------------
# Documents (CV uploads)
# ---------------------------------------------------------------------------


async def _read_limited(upload: UploadFile, limit: int) -> bytes:
    chunks, total = [], 0
    while True:
        chunk = await upload.read(64 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > limit:
            raise DocumentRejected(
                "file_too_large",
                f"The file is larger than the {config.MAX_FILE_MB} MB limit.",
                "Upload a smaller file — for example, export the CV without images.",
            )
        chunks.append(chunk)
    return b"".join(chunks)


@app.post("/api/documents", response_model=UploadResponse)
async def upload_documents(files: list[UploadFile] = File(default=[])):
    """Validate and extract CV files. Each file is accepted or rejected individually."""
    try:
        if not files:
            raise TraceAPIError(
                400, "no_files", "No files were received.",
                "Choose one or more CV files (PDF, DOCX or TXT) and upload again.",
            )
        if len(files) > config.MAX_FILES_PER_UPLOAD:
            raise TraceAPIError(
                400, "too_many_files", f"At most {config.MAX_FILES_PER_UPLOAD} files can be uploaded at once.",
                "Upload the CVs in smaller batches.",
            )
        accepted: list[DocumentDetail] = []
        rejected: list[UploadRejection] = []
        for upload in files:
            name = sanitize_filename(upload.filename)
            try:
                data = await _read_limited(upload, config.MAX_FILE_BYTES)
                doc = await run_in_threadpool(extract_document, name, data)
                store.add(doc)
                accepted.append(doc.to_detail())
            except DocumentRejected as rej:
                rejected.append(UploadRejection(filename=name, code=rej.code, message=rej.message, recovery=rej.recovery))
        logger.info(
            "upload processed accepted=%d rejected=%d codes=%s",
            len(accepted), len(rejected), ",".join(r.code for r in rejected) or "-",
        )
        return UploadResponse(accepted=accepted, rejected=rejected)
    finally:
        for upload in files:  # closes (and so deletes) any spooled temporary file
            await upload.close()


@app.get("/api/documents/{document_id}", response_model=DocumentDetail)
def get_document(document_id: str):
    doc = store.get(document_id)
    if doc is None:
        raise _document_not_found()
    return doc.to_detail()


@app.delete("/api/documents/{document_id}")
def delete_document(document_id: str):
    deleted = store.delete(document_id)
    return {"document_id": document_id, "deleted": deleted}


def _document_not_found() -> TraceAPIError:
    return TraceAPIError(
        404, "document_not_found", "This CV is no longer on the TRACE server.",
        f"Uploaded CVs are kept in memory for up to {config.DOCUMENT_TTL_SECONDS // 60} minutes and are "
        "cleared when the server restarts. Remove it from the list and upload the file again.",
    )


# ---------------------------------------------------------------------------
# Analysis — the only route that can call Gemini
# ---------------------------------------------------------------------------


@app.post("/api/analyze", response_model=CandidateReview)
def analyze(req: AnalyzeRequest):
    doc = store.get(req.document_id)
    if doc is None:
        raise _document_not_found()
    return analyze_document(req.job, doc)


# ---------------------------------------------------------------------------
# Optional synthetic demo mode
# ---------------------------------------------------------------------------


@app.post("/api/demo/load")
def load_demo():
    if not config.SYNTHETIC_DATA_PATH.exists():
        raise TraceAPIError(404, "demo_unavailable", "The synthetic demo data file is missing.", "Restore data/synthetic_data.json.")
    docs = demo.load_demo_documents()
    try:
        for doc in docs:
            store.add(doc)
    except DocumentRejected as rej:
        for doc in docs:
            store.delete(doc.document_id)
        raise TraceAPIError(409, rej.code, rej.message, rej.recovery)
    return {"notice": demo.DEMO_NOTICE, "job": demo.demo_job(), "documents": [d.to_detail() for d in docs]}


@app.get("/api/personas")
def get_personas():
    """The three fictional coursework personas (Noor, David, Priya)."""
    return {"personas": demo.personas()}


# ---------------------------------------------------------------------------
# Human handover
# ---------------------------------------------------------------------------


@app.post("/api/handover", response_model=HandoverResponse)
def request_human_handover(req: HandoverRequest):
    """Build a handover packet for a human reviewer. Nothing is stored on the server."""
    if req.provider == Provider.GEMINI:
        source = "Gemini (AI-generated explanation, verified CV quote where shown)"
    elif req.provider == Provider.FALLBACK:
        source = "TRACE fallback (not AI-generated; nothing was verified)"
    else:
        source = "Not analysed"
    packet = {
        "handover_id": "HND-" + secrets.token_hex(4).upper(),
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "candidate": req.candidate_label,
        "requirement": req.requirement_label,
        "trace_status_at_handover": req.status.value if req.status else "not analysed",
        "result_source": source,
        "fallback_reason_code": req.fallback_reason_code or None,
        "cited_location": req.location_label or "none",
        "interviewer_note": req.interviewer_note or "No note provided.",
        "status": "Awaiting human reviewer",
        "safeguard_message": (
            "TRACE has stopped making automated claims about this item. Interpreting the evidence and "
            "any hiring judgement belong to the human interviewer."
        ),
        "next_steps": [
            "Read the relevant part of the CV yourself.",
            "Ask the candidate about this requirement during the interview.",
            "Record your own assessment in your organisation's interview rubric.",
        ],
        "stored_on_server": False,
    }
    logger.info("handover created id=%s", packet["handover_id"])
    return HandoverResponse(
        success=True,
        message="Handover packet created. This item is now with the human interviewer.",
        handover_packet=packet,
    )


# ---------------------------------------------------------------------------
# Frontend (React build in frontend/dist)
# ---------------------------------------------------------------------------

if (config.FRONTEND_DIST_DIR / "index.html").exists():
    app.mount("/", StaticFiles(directory=str(config.FRONTEND_DIST_DIR), html=True), name="frontend")
else:

    @app.get("/", response_class=HTMLResponse)
    def frontend_not_built():
        return (
            "<!doctype html><html lang='en'><head><meta charset='utf-8'><title>TRACE backend</title></head>"
            "<body><h1>TRACE backend is running</h1>"
            "<p>The React frontend has not been built yet. In a second terminal run:</p>"
            "<pre>cd frontend\nnpm install\nnpm run build</pre>"
            "<p>then restart this server, or use the dev server: <code>npm run dev</code> and open "
            "http://localhost:5173.</p><p>API docs: <a href='/docs'>/docs</a></p></body></html>"
        )
