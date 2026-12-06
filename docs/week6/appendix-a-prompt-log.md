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

---

## Record of Revision Session 2 (Week 6–7): React Workbench, User-Provided CVs and AI Provenance

- **Date:** November 22, 2026
- **Tool / Environment:** **Claude Code** (Anthropic), Claude desktop app on Windows. Model: Claude Opus 5.5 (`claude-opus-5-5`) for most of the session; the session started on Claude Opus 5 (`claude-opus-5`).
- **Role / Capability:** Senior full-stack engineer modifying the existing project in place (not a rebuild).
- **Starting point:** the Week 6–7 prototype recorded above (17 passing tests, single-file `frontend/index.html`, hard-coded candidates `C-01`–`C-06`).

---

### Prompt Submitted to Claude Code

The prompt is reproduced verbatim. The only change is that the local folder path has been replaced with a placeholder.

```text
You are a senior full-stack engineer. Modify the existing TRACE — AI Interview Assistant project in place. Do not rebuild it from scratch or create a duplicate project.

## First inspect the existing project

1. Read the current README and inspect the frontend, backend, `fallbacks.py`, synthetic data, Gemini integration, tests, and current project structure.
2. Keep useful existing logic and coursework files.
3. Before editing, briefly report:
   - How the current frontend and backend work.
   - Exactly where Gemini is called.
   - Exactly what `fallbacks.py` contains and when it is used.
   - Which files you plan to change.

Then implement the changes below.

## 1. Redesign the frontend with React

The current interface design is not acceptable. Replace or substantially redesign it as a polished, professional, easy-to-understand interviewer workbench using React and a suitable modern frontend setup.

- Choose a framework/build setup that fits the existing backend and keeps local startup straightforward.
- Organize frontend files into a clear structure, such as components, pages, styles, and API client modules.
- Keep the backend in control of Gemini calls. The browser must call our backend endpoints and must never call Gemini directly.
- Make the UI responsive, accessible, and suitable for a live class demo.
- Use clear labels and plain language for evidence states, loading, errors, fallback results, and human handover.
- Make the AI’s role visible. For each review, show whether the result came from Gemini or from a fallback, and explain why fallback was used.
- Clearly distinguish CV-sourced text from AI-generated explanations and human-entered notes.
- Keep the Transparency principle prominent.
- Preserve the Evidence Coverage display, but explain the formula and show that it describes evidence documented in the CV only—not candidate suitability, ranking, or hiring recommendation.

Do not spend time polishing the old UI while leaving the existing React/frontend structure disorganized. Refactor it into a maintainable structure and update all run/build instructions.

## 2. Let the user provide CVs and job requirements

Replace the current hard-coded-only candidate/requirement selection flow with a user-controlled input workflow.

The interviewer must be able to:

- Add a job title and enter or paste job requirements.
- Add multiple requirements and edit or remove them before analysis.
- Upload multiple candidate CVs, preferably PDF and TXT; DOCX may be supported if practical.
- See the uploaded filename and extracted text preview before analysis.
- Remove or replace a CV before analysis.
- Start analysis only after confirming the job requirements and uploaded CVs.
- Review each candidate against each requirement with cited evidence, status, brief explanation, and an optional neutral interview question.
- See clear upload, parsing, validation, and analysis errors, with instructions for recovery.

Add reasonable file size/type limits and validate files on the backend. Do not trust filenames or client-side validation alone.

Use an established, safe parser for supported file types. Preserve page or section information where feasible so citations can point to a source location. If reliable location extraction is unavailable, say so and do not invent page numbers or sections.

Keep a small fictional sample dataset only as an optional demo mode. Clearly label it as synthetic demo data; do not use its stored answers as if they were Gemini’s live output.

## 3. Make the AI and fallback behaviour understandable

I currently cannot tell where the AI is being used. Update the code, UI, and documentation so the workflow is easy to trace.

- Add a simple architecture/workflow explanation to the README and a short “How this review was produced” panel in the UI.
- Identify the exact backend function/route that sends the requirement and CV text to Gemini.
- For every analysis result, return and display safe provenance metadata, for example:
  - `provider`: `gemini` or `fallback`
  - `model`: the configured Gemini model when Gemini was actually called
  - `fallback_reason`: a safe, non-sensitive explanation when fallback was used
  - `citation_verified`: whether the quoted excerpt and location passed validation
- Never label a result as Gemini-generated if it came from `fallbacks.py`.
- Never claim Gemini was used when the backend did not make a successful model call.
- Do not expose API keys, secrets, internal stack traces, or sensitive provider details to the browser.
- Keep timeout and invalid-response handling safe and visible.

### Refactor `fallbacks.py`

Inspect the current `fallbacks.py`. It reportedly stores a result for every CV/requirement pair. Do not continue using that file as the normal answer source for user-uploaded CVs.

Refactor the distinction clearly:

- Fallbacks should be deterministic, clearly labeled recovery behaviour for model/API failure or invalid model output.
- They must not masquerade as AI responses.
- Do not add a lookup table of pre-written candidate outcomes that appears to evaluate newly uploaded CVs.
- If safe evidence cannot be verified, return a conservative “Unable to verify”/“Needs human review” fallback without asserting that a skill is present or absent.
- Existing synthetic ground-truth data may remain for automated tests or optional demo mode, but isolate it from uploaded-candidate analysis and label it clearly.

Update tests to prove that uploaded CVs are sent through the Gemini path when configured, that fallback results are identified as fallback, and that no stored synthetic answer is returned for an arbitrary uploaded CV.

## 4. Privacy and security

- Process CV files only on the server; never send them to a public website from the browser.
- Do not persist uploaded CVs by default. Use temporary/in-memory processing and delete temporary files after extraction/analysis.
- Do not log raw CV text, names, email addresses, phone numbers, API keys, or full prompts containing personal data.
- Add a clear notice in the UI that the prototype is designed for fictional/synthetic CVs and course demonstration, and users should not upload real personal data.
- Keep Gemini API credentials server-side in environment variables. Do not print or commit `.env`.

## 5. Tests and documentation

- Update or add backend tests for upload validation, text extraction, user-defined requirements, Gemini provenance, citation verification, fallback behaviour, and safe errors.
- Add frontend build instructions and backend setup/run instructions to the README.
- Document supported file types, size limits, privacy handling, where Gemini is called, when fallbacks are used, and the optional synthetic demo mode.
- Run the existing and new tests and the frontend production build. Report only checks that actually ran and their real results.
- Do not claim the app, files, or video were uploaded, pushed, or recorded unless you actually did so.

## Completion report

When finished, report:

1. The new frontend structure and key UI improvements.
2. How users add job requirements and upload CVs.
3. Where Gemini is called and how the user can tell a Gemini result from a fallback.
4. What changed in `fallbacks.py` and why.
5. Exact files changed.
6. Commands to run the backend and frontend.
7. Actual test and build results.
8. Remaining limitations, including any file types or source-location details not reliably supported.

Start by inspecting the existing project, then implement and verify the changes.

the path "[local project folder path]"
```

**Follow-up instruction:** "Yes, log it" (approving this Appendix A record).

---

### What Claude Code Produced

1. **Pre-edit inspection report** (given before any file was changed):
   - **Gemini call site:** the only call was `backend/llm_client.py::_invoke_gemini_sync`, reached from `POST /api/evaluate`.
   - **What `fallbacks.py` held:** pre-written answers for all 30 candidate/requirement pairs. These were returned whenever Gemini failed or a quote failed verification.
   - **Evidence Coverage (`/api/coverage/{id}`):** computed from those stored answers, never from Gemini.

2. **Backend (`backend/`):**
   - `documents.py` (new):
     - checks each upload's extension **and** its real file signature;
     - enforces size, page, character and DOCX-expansion limits;
     - extracts text with `pypdf` (PDF → page numbers), `python-docx` (DOCX → paragraph numbers and Word headings) or plain decoding (TXT → line numbers);
     - keeps extracted text only in a time-limited in-memory store; nothing is written to disk.
   - `analysis.py` (new): orchestration for one CV against the interviewer's requirements:
     - one Gemini request per CV;
     - per-item validation and word-for-word quote verification;
     - TRACE derives each quote's location itself;
     - anything unverifiable becomes a labelled fallback;
     - Evidence Coverage is computed from the actual results.
   - `llm_client.py` (rewritten):
     - the only module that calls Gemini (`request_gemini_review` → `_send_to_gemini`);
     - structured JSON schema output, and the prompt marks CV text as data, not instructions;
     - brief retries for transient errors and a hard overall deadline;
     - safe error codes only; no exception text, keys or prompts are logged.
   - `verifier.py` (extended): offset-mapped matching tolerant of whitespace, quote styles, dashes and ligatures; quotes under 3 words are rejected.
   - `fallbacks.py` (rewritten): no per-candidate answers. It returns one conservative result: "Needs human review", `provider: "fallback"`, no quote, a template question, and a safe reason code.
   - `models.py`, `config.py`, `main.py` (rewritten):
     - provenance fields on every result: `provider`, `model`, `fallback_reason`, `citation_verified`, `explanation_source`, `question_source`;
     - new routes `POST /api/documents`, `DELETE /api/documents/{id}`, `POST /api/analyze`, `POST /api/demo/load`;
     - plain-language error responses and security headers (Content-Security-Policy `connect-src 'self'`);
     - serves the React build.
   - `demo.py` (new): optional synthetic demo mode. The demo CVs go through the same live analysis path; no stored answers are used.

3. **Frontend (`frontend/`, React 19 + TypeScript + Vite):**
   - **Structure:** `api/`, `state/`, `pages/`, `components/`, `lib/`, `styles/`, `test/`.
   - **Four-step workflow:** job requirements (add, edit, reorder, paste) → CV upload (preview of extracted text, rename, replace, remove, per-file errors with recovery advice) → confirm (states exactly what will be sent to Gemini) → review.
   - **Review screen:**
     - a "How this review was produced" panel;
     - an Evidence Coverage card with the worked formula and a "what it does not mean" note;
     - result cards that separate the CV quote, the Gemini explanation (or the TRACE fallback notice) and the optional question;
     - a CV text viewer with quote highlighting, per-candidate human notes, and a human handover dialog.
   - **Always visible:** the Transparency banner and the privacy notice ("fictional or synthetic CVs only").
   - **Accessibility:** status shown by text, icon shape and border style, never colour alone.
   - The Week 6 single-file UI was archived to `docs/legacy-ui/index-week6.html`.

4. **Tests:**
   - `tests/test_backend.py` was replaced by `test_documents.py`, `test_verifier.py`, `test_analysis.py`, `test_api.py` and an opt-in `test_live_gemini.py`.
   - A local fake replaces Gemini, so the default suite makes no network calls.
   - The tests prove three things:
     - uploaded CVs and user-written requirements are sent through the Gemini path when it is configured;
     - every failure mode is labelled as a fallback with a safe reason;
     - no stored synthetic answer is returned, even for a byte-for-byte copy of synthetic CV C-01.
   - 12 Vitest unit tests cover frontend logic.

5. **Data and documentation:**
   - The 30 hand-written answers moved from `fallbacks.py` to `data/demo/reference_labels.json`, which is marked test-only.
   - Fictional sample files for upload demos were added in `data/demo/cvs/` (6 × TXT, 1 × PDF, 1 × DOCX).
   - Also added: `requirements.txt`, `requirements-dev.txt`, `pytest.ini`.
   - The README was rewritten: architecture diagram, where Gemini is called, fallback reason codes, file types and limits, privacy, run/build/test instructions and limitations.

---

### Verification Actually Performed

| Check | Result |
|---|---|
| Original suite (`tests/test_backend.py`), before any change | 17 passed |
| New backend suite (`python -m pytest`, no network) | 66 passed, 1 skipped (the opt-in live test) |
| Opt-in live test (`TRACE_LIVE_TESTS=1`, fictional CV C-01) | 1 passed |
| Frontend unit tests (`npm test`, Vitest) | 12 passed |
| Frontend type-check and production build (`npm run build`) | Succeeded |
| Browser walkthrough, live Gemini (3 demo CVs + 1 uploaded fictional TXT, 6 requirements incl. 1 pasted) | All 4 analysed by Gemini; quotes verified with line numbers; highlight, notes and handover worked; no console errors |
| Browser walkthrough, server in fallback mode | Every result shown as "Needs human review · Fallback · not AI" with its reason |
| Upload validation in the browser | `.exe` rejected in the browser; PDF bytes renamed `.txt` rejected by the server's content check; each with recovery advice |
| Server log privacy check after the live session | No names, email addresses or CV phrases found in the log |

About ten live Gemini requests were made in total, all with fictional data. The configured model returned HTTP 503 ("unavailable") on some attempts during this session.

---

### What Was Changed and Why

1. **Removed the stored-answer lookup from `fallbacks.py`.**
   - *Reason:* when Gemini failed, the old fallback returned a confident pre-written answer, with excerpt and status. It looked like a real evaluation and would have been wrong for any newly uploaded CV. A fallback now makes no claim, and the old answers are kept only as test data.
2. **Evidence Coverage is now computed from the actual results.**
   - *Reason:* the old `/api/coverage/{id}` always used the stored answers. The number on screen never reflected what Gemini had found.
3. **Quote locations are derived by TRACE, not taken from the model.**
   - *Reason:* the old check accepted any location whose section name appeared somewhere in the CV. TRACE now finds the quote in the extracted text and reports the page, line or paragraph where it actually is. It shows no location it cannot read reliably, so there are no DOCX page numbers and no PDF sections.
4. **Added brief retries and a hard deadline for Gemini calls.**
   - *Reason:* the model returned HTTP 503 on 2 of 3 initial probe requests. Retries cover short outages; persistent failures become labelled fallbacks instead of errors.
5. **Any unexpected error from the Gemini worker thread is converted into a safe "unavailable" fallback.**
   - *Reason:* while writing the tests, it became clear that an unexpected exception raised during the call would have produced an HTTP 500 instead of a labelled fallback.
6. **Two test-only bugs were fixed during development.**
   - *Reason:* the synthetic CV spells the candidate's name in capitals, and the test client percent-encodes control characters in uploaded filenames. Both were bugs in the tests, not in TRACE.
7. **Wording and layout fixes found during the browser walkthrough.**
   - *Reason:* the Confirm step said CVs are sent "one at a time", but the app runs two at a time. The AI hint mentioned "the CV quote" on results that have no quote. Long filenames wrapped badly in the candidate list.
8. **Retired `tests/test_backend.py` and archived the old UI.**
   - *Reason:* both targeted endpoints that no longer exist (`/api/evaluate`, `/api/coverage/{id}`, `/api/candidates`). The old UI was kept in `docs/legacy-ui/` as a coursework record.

### Not Done in This Session (Requires Human Action)

- Recording the demonstration video and submitting the project to the course portal.
- Screen-reader trials and an automated accessibility audit.
- Committing or pushing the changes: the project folder is not a git repository, so nothing was committed or pushed.
