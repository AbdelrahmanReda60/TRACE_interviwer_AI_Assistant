# TRACE — AI Interview Assistant

## Project Overview

TRACE is a human-centered AI assistant for interviewers reviewing candidates who have already passed initial ATS filtering. It compares a human-confirmed job description (JD) with a candidate's CV, shows evidence for each job requirement, identifies unclear or absent evidence, summarizes documentation completeness, and suggests optional, neutral interview questions.

**Main HAI Principle: Transparency.** The interviewer must be able to see what evidence supports each observation, where it came from in the document, what remains uncertain, and how to correct an issue or hand the item over to a human.

---

## Scope and Safeguards

- **Human Decision Authority:** TRACE supports a human interviewer; it does **not** make hiring decisions.
- **No Automated Sorting:** No candidate ranking, scoring, rejection, shortlist generation, or prediction of job performance.
- **Missing Text Rule:** “Not found in CV” means supporting text was not found in the supplied document. *It is not proof that the candidate lacks the skill.*
- **Suggested Questions:** Optional, job-related, and editable by the interviewer.
- **Future Scope Boundary:** AI-led candidate interviews are a future extension, not part of the current project scope.
- **Fictional Data Only:** Coursework examples are fictional and synthetic (`C-01` to `C-06`). Real CVs, applicant data, and personal information are strictly prohibited.
- **Evidence Coverage Metric:** Calculated strictly as:
  $$\text{Evidence Coverage} = \frac{\text{Clear-evidence requirements (Found)}}{\text{All requirements}} \times 100\%$$
  It measures documentation completeness only, never a candidate fit score or hiring recommendation.

---

## Deliverables & Coursework Documentation Map

### Week 6–7 Implementation Support Deliverables

1. **Three-Stage Onboarding Flow:**  
   [`docs/week6/three-stage-onboarding.md`](file:///home/abdulrahman_reda/Projects/TRACE/docs/week6/three-stage-onboarding.md)  
   Details the *System does it* (observation), *Co-pilot* (guided review), and *User does it* (independent agency) flow stages. Maps how each persona (Noor, David, Priya) navigates the stages and identifies that **Transparency appears at Stage 1, second 1**.

2. **Feature Choice Board:**  
   [`docs/week6/feature-choice-board.md`](file:///home/abdulrahman_reda/Projects/TRACE/docs/week6/feature-choice-board.md)  
   Matrix of 9 key features, specifying what each does, target persona served, HAI Principle Ladder level (Levels 1–5), and designation (Core vs. Optional).

3. **Accessibility Plan & WCAG 2.1 AA Audit:**  
   [`docs/week6/accessibility-plan.md`](file:///home/abdulrahman_reda/Projects/TRACE/docs/week6/accessibility-plan.md)  
   Accessibility standards for interfaces and documents, triple-redundancy status indicators (text + icon + high contrast) specifically addressing **Persona P-02 David’s deuteranopia**, and an accessibility testing matrix distinguishing performed from planned checks.

4. **Full Test Set with 32 Labeled Prompts:**  
   [`docs/week6/labeled-test-prompts.md`](file:///home/abdulrahman_reda/Projects/TRACE/docs/week6/labeled-test-prompts.md)  
   Catalog of 32 labeled prompts across normal, edge case, out of scope, and unsafe scenarios covering all personas, testing transparency, ambiguous evidence, missing evidence, API failures, and safety refusals.

5. **Implementation Prompt Log (Appendix A):**  
   [`docs/week6/appendix-a-prompt-log.md`](file:///home/abdulrahman_reda/Projects/TRACE/docs/week6/appendix-a-prompt-log.md)  
   Uncensored log detailing the exact implementation prompt, the engineering agent tool (**Agy**), exact artifacts produced, modifications made, and rationale.

### Week 5 Baseline Deliverables

1. **Conversation Flow Diagram & Notes:** [`docs/week5/conversation-flow.md`](file:///home/abdulrahman_reda/Projects/TRACE/docs/week5/conversation-flow.md)
2. **System Architecture & Trust Boundaries:** [`docs/week5/system-architecture.md`](file:///home/abdulrahman_reda/Projects/TRACE/docs/week5/system-architecture.md)
3. **Shneiderman’s 8 Golden Rules Checklist:** [`docs/week5/shneiderman-checklist.md`](file:///home/abdulrahman_reda/Projects/TRACE/docs/week5/shneiderman-checklist.md)
4. **First Genuine Model Response Verification:** [`docs/week5/first-model-response.md`](file:///home/abdulrahman_reda/Projects/TRACE/docs/week5/first-model-response.md)
5. **Prompt Log for Week 3–5 Baseline:** [`docs/week5/appendix-a-prompt-log.md`](file:///home/abdulrahman_reda/Projects/TRACE/docs/week5/appendix-a-prompt-log.md)

---

## Running the Application Locally

### 1. Environment Configuration

Copy the example environment template and configure your Gemini API key:
```bash
cp .env.example .env
```
Edit `.env` (which is listed in `.gitignore` and never committed):
```ini
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_TIMEOUT_SECONDS=30
```
*Note: If `GEMINI_API_KEY` or `GOOGLE_API_KEY` is already present in your shell environment, the server detects it automatically.*

### 2. Start the Backend Server

Start the local FastAPI server with Uvicorn:
```bash
python3 -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

### 3. Open the Interviewer Workbench

Open your web browser and navigate to:
```text
http://127.0.0.1:8000/
```

### 4. Run the Automated Test Suite

Execute the focused pytest test suite (covers health, endpoints, verifier, fallbacks, coverage, handover, and live API call):
```bash
python3 -m pytest -v tests/test_backend.py
```

---

## Live-Demo Walkthrough Script ("Run of Show" — 5 Minutes)

When demonstrating TRACE live to instructors or peers, follow this sequence:

1. **Step 1: Scope, Boundaries & Architecture (1 minute)**
   - Open `http://127.0.0.1:8000/`.
   - Point to the **Scope Banner**: Explain that TRACE operates strictly *after* ATS filtering on a single finalist candidate (`C-01` to `C-06`) against 5 human-confirmed criteria.
   - Point out that TRACE does not rank, shortlist, or score candidates.
   - Show the **Architecture Diagram** (`docs/week5/system-architecture.md`): Highlight the project-owned FastAPI backend, synthetic knowledge source, server-side API key isolation, and the citation verification engine.

2. **Step 2: Candidate Selection & Evidence Coverage Calculation (1 minute)**
   - Click across candidate pills (`C-01` through `C-06`).
   - Point to the **Evidence Coverage** indicator (e.g. `80% · 4 of 5 requirements have clear CV evidence`).
   - State the calculation: `(Found ÷ Total) × 100%`.
   - Read the disclaimer: *"This describes evidence found in this CV only. It is not an applicant ability rating, fit score, or hiring recommendation."*

3. **Step 3: Live Backend AI Call with Citation Verification (1 minute)**
   - Select Candidate `C-01` (Amira Hassan) and `Python programming`.
   - Click `⚡ Run Live Backend AI Call` in the Quick Actions bar.
   - Show the loading spinner and receipt of the live response from the backend.
   - Point to the emerald verification banner: `✓ Citation verified: excerpt matched source CV text verbatim.`
   - Point out the exact cited quote (`"Built and maintained Python scripts for automated data extraction from vendor APIs..."`) and section citation (`Experience · p.1`).
   - Click **"Add to Notes"** to append the neutral suggested question to the interviewer scratchpad.

4. **Step 4: Error Handling, Safe Fallback & Human Handover Safeguard (1 minute)**
   - Click `⚠️ Trigger Fallback Safeguard` in the Quick Actions bar.
   - Read the approved fallback notice:
     > *"I couldn’t verify an answer from the selected CV and confirmed job requirements. I won’t guess. Review the source text, try again, or hand this item to the human interviewer."*
   - Click **"Hand Over to Human"**: Show the **Human Handover Modal**. Explain that TRACE halts automated claims, compiles the requirement criteria and source CV section into a handover packet, and logs the event to the backend (`/api/handover`), ensuring the human interviewer remains in full control.

5. **Step 5: Accessibility & Golden Rules Walkthrough (1 minute)**
   - In the persona dropdown, switch to **David — Team Lead (Deuteranopia Mode)**.
   - Explain that all statuses feature triple redundancy: explicit text (`Found in CV`, `Unclear in CV`, `No evidence found in CV`), distinct shapes/icons (`✓`, `⚠️`, `✕`), and high-contrast borders.
   - Open the **Shneiderman Rules** and **Feature Choice Board** modals to demonstrate design principle mapping.

---

## Project Materials Directory Map

```text
TRACE/
├── README.md                            # Project overview, setup, and presentation guide
├── .env.example                         # Environment configuration template (non-secret)
├── .env                                 # Local API secrets (gitignored, never committed)
├── .gitignore                           # Git exclusion rules (.env, __pycache__, etc.)
├── data/
│   └── synthetic_data.json              # 1 synthetic JD, 5 requirements, 6 CVs (C-01..C-06), 3 personas
├── backend/
│   ├── __init__.py                      # Python package marker
│   ├── config.py                        # Server & provider configuration (Gemini 3.5 Flash-Lite)
│   ├── models.py                        # Pydantic schemas for requests, evaluations, and handover
│   ├── llm_client.py                    # Thread-safe google-genai caller with timeout & JSON schema
│   ├── verifier.py                      # Verbatim source-span citation verifier against raw CV text
│   ├── fallbacks.py                     # Deterministic ground-truth evaluation repository
│   └── main.py                          # FastAPI application and REST endpoints
├── frontend/
│   └── index.html                       # Accessible, responsive interviewer workbench
├── tests/
│   └── test_backend.py                  # Automated test suite (17 passed tests)
├── docs/
│   ├── week5/
│   │   ├── conversation-flow.md         # Deliverable A: Mermaid flow diagram & recovery paths
│   │   ├── system-architecture.md       # Deliverable B: Architecture diagram & trust boundaries
│   │   ├── shneiderman-checklist.md     # Deliverable C: 8 Golden Rules verbatim mapping
│   │   ├── first-model-response.md      # Deliverable D: Sanitized record of verified live call
│   │   └── appendix-a-prompt-log.md     # Deliverable E: Full Week 3-5 prompt history
│   └── week6/
│       ├── three-stage-onboarding.md    # Week 6-7 Deliverable 1: 3-stage onboarding flow
│       ├── feature-choice-board.md      # Week 6-7 Deliverable 2: 9-feature matrix
│       ├── accessibility-plan.md        # Week 6-7 Deliverable 3: WCAG 2.1 AA plan & David's deuteranopia
│       ├── labeled-test-prompts.md      # Week 6-7 Deliverable 4: 32 labeled test prompts
│       └── appendix-a-prompt-log.md     # Week 6-7 Deliverable 5: Implementation prompt log
```

---

## Known Limitations & Tasks Requiring Human Action

1. **Coursework Submission / Video Recording:**
   - Recording the 5-minute live demonstration video and submitting the project ZIP / repository link to the course portal must be performed by the student.
2. **Provider Quotas & Key Management:**
   - The user must provide their own `GEMINI_API_KEY` in `.env` if testing in a different environment. Server-side key isolation ensures the key is never exposed.
3. **Screen Reader Trials:**
   - While code audits confirmed full ARIA landmarks and keyboard accessibility, end-to-end voice trials with external assistive screen reader devices (e.g. NVDA on Windows or VoiceOver on macOS) require human execution.
