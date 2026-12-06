"""
TRACE — Citation verifier (Transparency principle).

An excerpt is shown to the interviewer as CV evidence only if TRACE can find it
word-for-word in the text that the server itself extracted from the uploaded file.

Matching is case-insensitive and tolerant of formatting differences that do not change
the words: runs of whitespace and line breaks, smart vs straight quotes, dash variants,
ligatures (e.g. "ﬁ" -> "fi"), non-breaking spaces and soft hyphens. Anything else —
paraphrasing, "..." gaps, joined passages, fixed typos — fails verification.

The source location (page / line / paragraph) is then derived by TRACE from where the
match was found. Locations proposed by the model are never trusted.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Optional

# Quotes shorter than this are too weak to count as evidence ("Python" matches almost any CV).
MIN_EXCERPT_WORDS = 3

_CHAR_MAP = {
    "“": '"', "”": '"', "„": '"', "«": '"', "»": '"',
    "‘": "'", "’": "'", "‚": "'", "′": "'",
    "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "―": "-", "−": "-",
}
# Invisible characters that PDF/DOCX extraction sometimes leaves behind.
_DROP = {"­", "​", "‌", "‍", "⁠", "﻿"}
_EDGE_PUNCTUATION = " \"'.,;:-*•·"


def normalize_with_map(text: str) -> tuple[str, list[int]]:
    """
    Normalise *text* for matching and return (normalised_text, index_map), where
    index_map[i] is the offset in the original text of normalised character i.
    """
    out: list[str] = []
    index_map: list[int] = []
    prev_space = True  # strips leading whitespace
    for i, ch in enumerate(text or ""):
        if ch in _DROP:
            continue
        for c in unicodedata.normalize("NFKC", ch):
            c = _CHAR_MAP.get(c, c)
            for lc in c.lower():
                if lc.isspace():
                    if prev_space:
                        continue
                    out.append(" ")
                    index_map.append(i)
                    prev_space = True
                else:
                    out.append(lc)
                    index_map.append(i)
                    prev_space = False
    if out and out[-1] == " ":
        out.pop()
        index_map.pop()
    return "".join(out), index_map


def normalize_text(text: str) -> str:
    """Normalised (lower-cased, whitespace-collapsed) form of *text* used for matching."""
    return normalize_with_map(text)[0]


def _clean_excerpt(excerpt: str) -> str:
    norm = normalize_text(excerpt)
    return norm.strip(_EDGE_PUNCTUATION)


@dataclass
class CitationMatch:
    """Outcome of looking for an excerpt in a document's text."""

    verified: bool
    reason: str  # "verified" | "empty" | "too_short" | "not_found"
    start: Optional[int] = None  # offsets into the ORIGINAL text
    end: Optional[int] = None
    matched_text: str = ""  # the CV's own text for the match, whitespace collapsed


def find_excerpt(excerpt: str, source_text: str) -> CitationMatch:
    """Locate *excerpt* in *source_text*. Returns offsets into the original text when verified."""
    cleaned = _clean_excerpt(excerpt or "")
    if not cleaned:
        return CitationMatch(verified=False, reason="empty")
    if len(cleaned.split()) < MIN_EXCERPT_WORDS:
        return CitationMatch(verified=False, reason="too_short")

    norm_source, index_map = normalize_with_map(source_text)
    pos = norm_source.find(cleaned)
    if pos < 0:
        return CitationMatch(verified=False, reason="not_found")

    start = index_map[pos]
    end = index_map[pos + len(cleaned) - 1] + 1
    matched = re.sub(r"\s+", " ", source_text[start:end]).strip()
    return CitationMatch(verified=True, reason="verified", start=start, end=end, matched_text=matched)


# ---------------------------------------------------------------------------
# Backwards-compatible helper (used by tests and the demo reference-label check)
# ---------------------------------------------------------------------------


@dataclass
class VerificationResult:
    is_verified: bool
    excerpt: str
    matched_text: str
    explanation: str


def verify_excerpt(excerpt: str, cv_text: str) -> VerificationResult:
    match = find_excerpt(excerpt, cv_text)
    if match.verified:
        explanation = "Citation verified: excerpt matched the source CV text word-for-word."
    elif match.reason == "empty":
        explanation = "No excerpt provided to verify."
    elif match.reason == "too_short":
        explanation = f"Citation verification FAILED: excerpt is shorter than {MIN_EXCERPT_WORDS} words."
    else:
        explanation = (
            "Citation verification FAILED: the quoted excerpt does not appear word-for-word in the "
            "source CV text, so it is not presented as evidence."
        )
    return VerificationResult(match.verified, excerpt, match.matched_text, explanation)
