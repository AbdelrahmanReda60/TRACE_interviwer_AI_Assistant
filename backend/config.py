"""
TRACE — Server Configuration
Reads environment variables and provides typed settings for the backend.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from project root (if present)
_project_root = Path(__file__).resolve().parent.parent
load_dotenv(_project_root / ".env")

# ---------------------------------------------------------------------------
# Gemini API Configuration
# ---------------------------------------------------------------------------
# Check both GEMINI_API_KEY and GOOGLE_API_KEY for seamless setup
GEMINI_API_KEY: str = (
    os.environ.get("GEMINI_API_KEY", "").strip()
    or os.environ.get("GOOGLE_API_KEY", "").strip()
)
GEMINI_MODEL: str = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_TIMEOUT_SECONDS: int = int(os.environ.get("GEMINI_TIMEOUT_SECONDS", "30"))

# Provider selection (default: gemini, supports offline/demo fallback mode)
TRACE_PROVIDER: str = os.environ.get("TRACE_PROVIDER", "gemini").lower()

# ---------------------------------------------------------------------------
# Data paths
# ---------------------------------------------------------------------------
SYNTHETIC_DATA_PATH: Path = _project_root / "data" / "synthetic_data.json"
FRONTEND_DIR: Path = _project_root / "frontend"

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------
HOST: str = os.environ.get("TRACE_HOST", "127.0.0.1")
PORT: int = int(os.environ.get("TRACE_PORT", "8000"))
