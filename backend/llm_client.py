"""
TRACE — Gemini LLM Client
Calls the Gemini API for evidence evaluation with structured output.
The API key is read strictly from the server environment — never exposed in frontend code,
browser responses, logs, or network requests.
"""

from __future__ import annotations
import json
import logging
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from typing import Optional

from backend.config import GEMINI_API_KEY, GEMINI_MODEL, GEMINI_TIMEOUT_SECONDS

logger = logging.getLogger("trace.llm")


class GeminiTimeoutError(Exception):
    """Raised when the Gemini API call exceeds the configured timeout."""
    pass


class GeminiUnavailableError(Exception):
    """Raised when the Gemini API is unreachable, unauthenticated, or returns invalid output."""
    pass


# ---------------------------------------------------------------------------
# Strict System Prompt Enforcing Transparency & Grounding Rules
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """\
You are TRACE, a human-centered AI evidence-verification assistant for interviewers.
Your role is to help a human interviewer review candidates who have already passed ATS filtering.

CRITICAL RULES — FOLLOW STRICTLY:
1. You are evaluating ONE candidate CV against ONE job requirement.
2. Evaluate ONLY whether the provided CV text contains evidence for that requirement.
3. Ground every claim strictly in the supplied CV text. Do NOT infer unstated skills, qualifications, or experience.
4. NEVER make a hiring decision, recommend hiring/rejection, rank candidates, or predict job performance.
5. Set status to EXACTLY one of:
   - "Found": Clear, explicit evidence is present in the CV text.
   - "Unclear": Evidence is ambiguous, indirect, or incomplete in the CV text.
   - "No evidence found in CV": The CV text does not mention the requirement.
6. When status is "Found" or "Unclear", the excerpt MUST be an EXACT, VERBATIM substring copied directly from the CV text.
7. When status is "No evidence found in CV", set excerpt to "" and source_location to "".
8. In the explanation:
   - Explain in plain language why this status was assigned based on the document text.
   - If evidence is missing, state explicitly that this means the CV text does not mention it, and emphasize that this is NOT proof that the candidate lacks the skill.
9. Suggest one neutral, optional, job-related follow-up question the interviewer could ask to probe or verify this area.
10. Return ONLY a valid JSON object matching the requested schema. No code fences, no markdown formatting outside JSON.

JSON Schema:
{
  "status": "Found" | "Unclear" | "No evidence found in CV",
  "excerpt": "exact verbatim quote from CV text, or empty string",
  "source_location": "section header and page marker from CV, e.g. 'Experience · p.1', or empty string",
  "explanation": "plain-language explanation of findings",
  "suggested_question": "neutral, job-related follow-up question"
}
"""


def _invoke_gemini_sync(cv_text: str, requirement_label: str, requirement_description: str) -> dict:
    """Internal synchronous worker that invokes google-genai Client."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=GEMINI_API_KEY)

    user_prompt = (
        f"### Human-Approved Job Requirement\n"
        f"Label: {requirement_label}\n"
        f"Description: {requirement_description}\n\n"
        f"### Candidate CV Text\n"
        f"{cv_text}\n\n"
        f"Analyze the CV text against this requirement. Follow all rules. Output the JSON object now:"
    )

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            temperature=0.1,  # Low temperature for deterministic, factual grounding
            max_output_tokens=1024,
        ),
    )

    raw_text = response.text
    if not raw_text:
        raise GeminiUnavailableError("Gemini returned an empty response.")

    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        cleaned = "\n".join(lines).strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise GeminiUnavailableError(f"Gemini output was not valid JSON: {exc}")

    # Validate required keys
    for field in ("status", "explanation"):
        if field not in data:
            raise GeminiUnavailableError(f"Gemini response missing required key '{field}'")

    # Normalize status to canonical enum strings
    status_str = str(data.get("status", "")).strip().lower()
    if "not" in status_str or "no evidence" in status_str or "none" in status_str:
        norm_status = "No evidence found in CV"
    elif "unclear" in status_str or "ambiguous" in status_str:
        norm_status = "Unclear"
    elif "found" in status_str:
        norm_status = "Found"
    else:
        norm_status = "Unclear"

    data["status"] = norm_status
    data.setdefault("excerpt", "")
    data.setdefault("source_location", "")
    data.setdefault("suggested_question", "")
    data["source_label"] = "Gemini AI"

    return data


def call_gemini(
    cv_text: str,
    requirement_label: str,
    requirement_description: str,
) -> dict:
    """
    Call the Gemini API with strict timeout and error handling.
    Executes in a ThreadPoolExecutor to prevent main-thread blocking.
    """
    if not GEMINI_API_KEY or GEMINI_API_KEY in ("your_gemini_api_key_here", ""):
        raise GeminiUnavailableError(
            "GEMINI_API_KEY is not configured on the server. Please check .env or environment variables."
        )

    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(
        _invoke_gemini_sync,
        cv_text,
        requirement_label,
        requirement_description
    )

    try:
        result = future.result(timeout=GEMINI_TIMEOUT_SECONDS)
        return result
    except FuturesTimeoutError:
        executor.shutdown(wait=False, cancel_futures=True)
        logger.warning("Gemini API call timed out after %ds", GEMINI_TIMEOUT_SECONDS)
        raise GeminiTimeoutError(f"Gemini API call timed out after {GEMINI_TIMEOUT_SECONDS} seconds.")
    except GeminiUnavailableError:
        raise
    except Exception as exc:
        logger.error("Error during Gemini API execution: %s", exc)
        raise GeminiUnavailableError(f"Gemini service error: {exc}")
    finally:
        executor.shutdown(wait=False)
