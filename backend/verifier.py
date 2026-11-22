"""
TRACE — Citation & Source-Span Verifier
Enforces the Transparency HAI principle:
Every evidence claim presented as 'verified' must cite an excerpt that appears
verbatim in the candidate's source CV text. If citation verification fails,
the claim must NOT be displayed as verified evidence.
"""

from __future__ import annotations
import re
from dataclasses import dataclass


@dataclass
class VerificationResult:
    """Result of verifying an excerpt against a candidate's CV text."""
    is_verified: bool
    excerpt: str
    matched_text: str
    explanation: str


def normalize_text(text: str) -> str:
    """Normalize text by collapsing whitespace, normalizing unicode quotes and dashes."""
    if not text:
        return ""
    # Normalize unicode smart quotes and dashes to ascii
    text = (
        text.replace("“", "\"")
        .replace("”", "\"")
        .replace("‘", "'")
        .replace("’", "'")
        .replace("–", "-")
        .replace("—", "-")
        .replace("…", "...")
    )
    # Collapse whitespace
    return re.sub(r"\s+", " ", text).strip()


def verify_excerpt(excerpt: str, cv_text: str) -> VerificationResult:
    """
    Verify that *excerpt* appears verbatim (modulo whitespace and smart punctuation) in *cv_text*.

    Returns VerificationResult:
    - is_verified=True if normalized excerpt is found in normalized CV text.
    - is_verified=False otherwise.
    """
    if not excerpt or not excerpt.strip():
        # Empty excerpt cannot be verified as an evidence quote
        return VerificationResult(
            is_verified=False,
            excerpt=excerpt,
            matched_text="",
            explanation="No excerpt provided to verify."
        )

    norm_excerpt = normalize_text(excerpt).lower()
    norm_cv = normalize_text(cv_text).lower()

    # 1. Exact normalized match
    if norm_excerpt in norm_cv:
        return VerificationResult(
            is_verified=True,
            excerpt=excerpt,
            matched_text=norm_excerpt,
            explanation="Citation verified: excerpt matched source CV text verbatim."
        )

    # 2. Match with leading/trailing quotes or punctuation stripped
    stripped_excerpt = norm_excerpt.strip("\"'.,;:- ")
    if stripped_excerpt and stripped_excerpt in norm_cv:
        return VerificationResult(
            is_verified=True,
            excerpt=excerpt,
            matched_text=stripped_excerpt,
            explanation="Citation verified: excerpt matched source CV text (punctuation normalized)."
        )

    # 3. Citation failed verification
    return VerificationResult(
        is_verified=False,
        excerpt=excerpt,
        matched_text="",
        explanation=(
            "Citation verification FAILED: the quoted excerpt does not match the "
            "source CV text verbatim. To protect transparency, this claim is not presented as verified."
        )
    )


def verify_source_location(source_location: str, cv_text: str) -> bool:
    """
    Check whether the cited source location (e.g. 'Experience · p.1')
    corresponds to a known section header in the CV text.
    """
    if not source_location or not source_location.strip():
        return False

    norm_loc = normalize_text(source_location).lower()
    norm_cv = normalize_text(cv_text).lower()

    # Direct match of full location (e.g. "summary · p.1")
    if norm_loc in norm_cv:
        return True

    # Section header match before separator (e.g. "summary" or "experience")
    section_name = norm_loc.split("·")[0].split("-")[0].strip()
    if section_name and section_name in norm_cv:
        return True

    return False
