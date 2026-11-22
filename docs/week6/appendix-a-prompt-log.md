# TRACE — Appendix A: Engineering Prompt Log (Week 6–7)

This document records the exact prompts, tools, agent actions, outputs, and modifications made during the Week 6–7 implementation phase of the TRACE prototype.

---

## Record of Implementation Session (Week 6–7 Check-In)

- **Date:** November 22, 2026
- **Tool / Environment:** **Agy** (Antigravity Autonomous Engineering Agent)
- **Role / Capability:** Senior Full-Stack Engineer and HAI Designer

---

### Prompt Submitted to Agy

```text
You are a senior full-stack engineer and HAI (Human, Computer, and AI Interaction) designer. Build and refine a complete, runnable prototype for my course project, TRACE — AI Interview Assistant.

## Project purpose
TRACE helps a human interviewer review candidates who have already passed ATS filtering. For each candidate, it compares the CV with a human-approved job description, shows evidence for each requirement, identifies missing or uncertain evidence, summarizes strengths and gaps, and suggests neutral interview questions.
TRACE is a decision-support tool. It must never automatically reject, rank, or make a final hiring decision about a candidate. An AI-conducted first-round interview is a possible future extension and is out of scope for this version.

[... Full specification including Scope, Evidence Coverage, HAI Transparency Principle, Gemini API Requirements, Synthetic Data & Privacy, Accessibility for Persona P-02 David with Deuteranopia, 3-Stage Onboarding Flow, Feature Choice Board, Accessibility Plan, 30+ Labeled Test Prompts, Automated Test Suite, and Local Execution Verification ...]

API key: [Provided securely via environment variable GEMINI_API_KEY]
```

---

### What Agy Produced

1. **Synthetic Knowledge Base (`data/synthetic_data.json`):**
   - 1 Human-confirmed Job Description for "Junior Software Developer" at "NovaTech Solutions" with 5 explicit requirements (`req-python`, `req-teamwork`, `req-testing`, `req-cloud`, `req-communication`).
   - 6 detailed fictional candidate CVs (`C-01` through `C-06`) with section markers (`· p.1`, `· p.2`) and varying evidence profiles (strong, ambiguous, missing).
   - 3 fictional user personas (`P-01 Noor`, `P-02 David`, `P-03 Priya`) with distinct AI familiarity levels, cultural backgrounds, and David's deuteranopia accessibility profile.

2. **Backend Engineering Core (`backend/`):**
   - `config.py`: Reads environment configuration (`GEMINI_API_KEY`, `GEMINI_MODEL`, `SYNTHETIC_DATA_PATH`), isolating secret keys from frontend code.
   - `models.py`: Pydantic v2 schemas for request evaluation, three-state evidence results (`Found`, `Unclear`, `No evidence found in CV`), evidence coverage metrics, and human handover dossiers.
   - `verifier.py`: Source-span citation verifier that normalizes whitespace and punctuation, guaranteeing that every claimed quote exists verbatim in the candidate's CV text.
   - `fallbacks.py`: Complete deterministic ground-truth evaluation repository mapping all 30 (candidate, requirement) pairs to verified verbatim excerpts, providing instant safe recovery under network or API limits.
   - `llm_client.py`: Thread-safe caller using the official `google-genai` SDK (`gemini-3.5-flash-lite`), enforcing strict temperature (0.1), JSON schema generation, and ThreadPoolExecutor timeout safeguards.
   - `main.py`: Project-owned FastAPI server exposing REST endpoints (`/api/health`, `/api/job-description`, `/api/candidates`, `/api/personas`, `/api/evaluate`, `/api/coverage/{id}`, `/api/handover`) and serving the frontend application.

3. **Accessible Interviewer Workbench (`frontend/index.html`):**
   - Three-column responsive layout with visible focus rings, ARIA landmarks, and keyboard navigation.
   - Evidence Coverage display strictly labeled with formula explanation and anti-ranking disclaimer.
   - Triple-redundancy status indicators (text label + icon + high-contrast borders) ensuring full accessibility for David's deuteranopia.
   - Exact CV excerpt box with live verbatim highlighting in the raw CV view.
   - Neutral question management: Accept (Add to Notes), Edit, Discard.
   - Human Handover modal with dossier compilation and audit logging.
   - Floating Undo bar allowing 1-click action reversal.
   - Interactive modals for the 3-Stage Onboarding Flow, Shneiderman's 8 Golden Rules, and the Feature Choice Board.

4. **Automated Backend Test Suite (`tests/test_backend.py`):**
   - 17 automated test cases verifying health check, endpoints, verbatim citation matching, hallucination rejection, safe fallbacks, coverage formulas, handover packets, and an end-to-end live Gemini API call.
   - Test execution result: **17 passed in 3.71s** with 100% success rate.

5. **Week 6–7 Design and Implementation Support Materials (`docs/week6/`):**
   - `three-stage-onboarding.md`: Full breakdown of System Does It, Co-Pilot, and User Does It across Noor, David, and Priya, highlighting that Transparency appears at Stage 1, second 1.
   - `feature-choice-board.md`: 9 features mapped to personas, HAI Principle Ladder levels, and Core/Optional designations.
   - `accessibility-plan.md`: Standards, David's deuteranopia adaptations, interface/document checks, and verification matrix distinguishing performed from planned checks.
   - `labeled-test-prompts.md`: 32 labeled prompts with required columns (`ID`, `Prompt`, `Expected behaviour`, `Type`, `Persona`, `Tests principle?`).

---

### What Was Changed and Why

1. **Replaced Legacy SDK with Official `google-genai` SDK:**
   - *Reason:* Google's current API guidelines recommend `google-genai` with `client.models.generate_content` and `types.GenerateContentConfig`.
2. **Fixed Excerpt Wording Alignment in `backend/fallbacks.py`:**
   - *Reason:* Automated test `test_verify_excerpt_verbatim_match` initially caught a slight wording discrepancy between an early draft excerpt and the synthetic CV text in `data/synthetic_data.json`. The verifier successfully functioned as a safeguard, catching the mismatch. The fallback string was updated to match the raw CV text verbatim, ensuring 100% citation verification.
3. **Implemented ThreadPoolExecutor in `llm_client.py`:**
   - *Reason:* Python's `signal.alarm` raises `ValueError` when invoked from non-main worker threads in FastAPI. Using `concurrent.futures.ThreadPoolExecutor` ensures thread-safe timeout enforcement without crashing worker threads.
4. **Enhanced Status Badges with Icon and Pattern Redundancy:**
   - *Reason:* To directly support Persona P-02 (David) with deuteranopia, colour alone is never used to convey status. Every badge now combines explicit text (`Found in CV`, `Unclear in CV`, `No evidence found in CV`) with distinct iconography (`✓`, `⚠️`, `✕`) and high-contrast borders.
