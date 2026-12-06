"""
TRACE — Optional synthetic demo mode.

Loads the FICTIONAL job description and a few FICTIONAL CVs from
``data/synthetic_data.json`` into the same in-memory document store that uploads use,
flagged ``is_demo=True`` so the UI labels them as synthetic demo data.

Demo CVs are analysed through exactly the same path as uploaded CVs (Gemini when it is
configured, otherwise a labelled fallback). No stored or pre-written answers are returned:
the hand-written reference labels in ``data/demo/reference_labels.json`` are used only by
the automated tests.
"""

from __future__ import annotations

import json
from functools import lru_cache

from backend import config
from backend.documents import StoredDocument, extract_document

DEMO_CANDIDATE_IDS = ("C-01", "C-02", "C-06")

DEMO_NOTICE = (
    "Synthetic demo data: this job and these CVs are fictional and were written for the TRACE "
    "coursework. They are analysed live through the same path as uploaded CVs — no stored answers are used."
)


@lru_cache(maxsize=1)
def _dataset() -> dict:
    with open(config.SYNTHETIC_DATA_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def demo_job() -> dict:
    jd = _dataset()["job_description"]
    return {
        "title": f"{jd['title']} (synthetic demo)",
        "requirements": [
            {"id": r["id"], "label": r["label"], "description": r["description"]} for r in jd["requirements"]
        ],
    }


def demo_filename(candidate: dict) -> str:
    return f"{candidate['id']}_{candidate['name'].replace(' ', '_')}_SYNTHETIC.txt"


def load_demo_documents() -> list[StoredDocument]:
    """Build demo documents with the normal TXT extractor (same validation as uploads)."""
    docs = []
    for candidate in _dataset()["candidates"]:
        if candidate["id"] in DEMO_CANDIDATE_IDS:
            docs.append(extract_document(demo_filename(candidate), candidate["cv_text"].encode("utf-8"), is_demo=True))
    return docs


def personas() -> list[dict]:
    return _dataset().get("personas", [])
