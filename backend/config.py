"""
TRACE — Server configuration.

Every value comes from environment variables, optionally loaded from the project's
``.env`` file. Secrets (``GEMINI_API_KEY``) stay on the server: no endpoint returns
them and nothing logs them.

Other modules read these values through the module (``config.GEMINI_MODEL``) at call
time, so tests can override them safely with ``monkeypatch.setattr``.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


# ---------------------------------------------------------------------------
# AI provider (Gemini) — server-side only
# ---------------------------------------------------------------------------
_PLACEHOLDER_KEYS = {"", "your_gemini_api_key_here"}

GEMINI_API_KEY: str = (
    os.environ.get("GEMINI_API_KEY", "").strip()
    or os.environ.get("GOOGLE_API_KEY", "").strip()
)
GEMINI_MODEL: str = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
GEMINI_TIMEOUT_SECONDS: int = _int_env("GEMINI_TIMEOUT_SECONDS", 45)
# Attempts for transient provider errors (HTTP 429/5xx), inside the timeout above.
GEMINI_MAX_ATTEMPTS: int = max(1, _int_env("GEMINI_MAX_ATTEMPTS", 3))

# "gemini" (default) calls Gemini when a key is configured.
# "fallback" switches AI analysis off: every result is a labelled fallback.
TRACE_PROVIDER: str = os.environ.get("TRACE_PROVIDER", "gemini").strip().lower()


def gemini_configured() -> bool:
    """True when the server is allowed to call Gemini and has a usable API key."""
    return TRACE_PROVIDER == "gemini" and GEMINI_API_KEY not in _PLACEHOLDER_KEYS


# ---------------------------------------------------------------------------
# CV upload limits (enforced on the server; the browser check is only a hint)
# ---------------------------------------------------------------------------
MAX_FILE_MB: int = max(1, _int_env("TRACE_MAX_FILE_MB", 5))
MAX_FILE_BYTES: int = MAX_FILE_MB * 1024 * 1024
MAX_FILES_PER_UPLOAD: int = 10
MAX_DOCUMENTS_IN_MEMORY: int = 20
MAX_PDF_PAGES: int = 30
MAX_DOCX_UNCOMPRESSED_BYTES: int = 25 * 1024 * 1024  # zip-bomb guard
MIN_EXTRACTED_CHARS: int = 40
MAX_EXTRACTED_CHARS: int = 60_000
DOCUMENT_TTL_SECONDS: int = _int_env("TRACE_DOCUMENT_TTL_SECONDS", 60 * 60)

# Supported extensions -> internal file type
ALLOWED_EXTENSIONS: dict[str, str] = {".pdf": "pdf", ".txt": "txt", ".docx": "docx"}

# ---------------------------------------------------------------------------
# Job requirement limits
# ---------------------------------------------------------------------------
MAX_REQUIREMENTS: int = 12
MAX_JOB_TITLE_CHARS: int = 120
MAX_REQUIREMENT_LABEL_CHARS: int = 120
MAX_REQUIREMENT_DESCRIPTION_CHARS: int = 600
MAX_NOTE_CHARS: int = 4000

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SYNTHETIC_DATA_PATH: Path = PROJECT_ROOT / "data" / "synthetic_data.json"
DEMO_DIR: Path = PROJECT_ROOT / "data" / "demo"
FRONTEND_DIST_DIR: Path = PROJECT_ROOT / "frontend" / "dist"

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------
HOST: str = os.environ.get("TRACE_HOST", "127.0.0.1")
PORT: int = _int_env("TRACE_PORT", 8000)
# Only needed if the Vite dev server is opened without its /api proxy.
CORS_ORIGINS: list[str] = [
    o.strip()
    for o in os.environ.get(
        "TRACE_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if o.strip()
]
APP_VERSION: str = "2.0.0"
