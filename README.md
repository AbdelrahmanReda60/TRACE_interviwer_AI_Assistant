# TRACE — AI Interview Assistant

## Project overview

TRACE is a human-centred AI assistant for interviewers reviewing candidates who have already
passed initial ATS filtering. The interviewer writes the job requirements and uploads candidate
CVs. For each CV and each requirement, TRACE shows:

- the evidence it found, as a **word-for-word quote** with its page, line or paragraph number;
- what is unclear or not mentioned;
- an optional, neutral interview question.

**Main HAI principle: Transparency.** The interviewer must always be able to see:

- what evidence supports each observation and where it is in the file;
- who wrote each piece of text (the CV, Gemini, a TRACE fallback rule, or the interviewer);
- what could not be verified;
- how to hand an item over to a human.

> **Prototype for fictional / synthetic CVs only.** Do not upload real personal data. TRACE is a
> course demonstration, not a production hiring system.

---

## Interface preview

The review screen keeps evidence coverage, source CV text, interviewer notes, and requirement-level findings visible together.

![TRACE review screen showing evidence coverage, extracted CV text, notes, and requirement findings](docs/images/trace-review-screen.png)

---

## Scope and safeguards

- **Human decision authority.** TRACE supports a human interviewer. It does **not** make hiring decisions.
- **No automated sorting.** There is no ranking, scoring, rejection, shortlisting or job-performance
  prediction. Candidates are listed in upload order.
- **Missing-text rule.** "No evidence found in CV" means supporting text was not found in the supplied
  document. *It is not proof that the candidate lacks the skill.*
- **Verified quotes only.** A quote is shown as CV evidence only if TRACE finds it word-for-word in
  the text it extracted from the file. TRACE derives the location itself; it never takes it from the AI.
- **Honest provenance.** Every result says whether it came from **Gemini** or from a **TRACE fallback**,
  and why a fallback was used.
- **Suggested questions** are optional and job-related. Questions that touch on personal or protected
  characteristics are replaced by a neutral TRACE template.
- **Evidence Coverage** = `requirements with status Found ÷ all requirements × 100`. It measures
  **documentation in this CV only**. It is never a fit score, ranking or hiring recommendation, and
  candidates are never sorted by it.
- **Future scope.** AI-led candidate interviews are a future extension, not part of this project.

---

## How a review is produced (architecture)

```mermaid
flowchart LR
    subgraph Browser["Browser — React app (frontend/)"]
        UI["Interviewer workbench<br/>steps: requirements → CVs → confirm → review"]
    end
    subgraph Server["TRACE server — FastAPI (backend/)"]
        UP["POST /api/documents<br/>documents.py: validate + extract text"]
        MEM[("In-memory store<br/>no disk, 60-min TTL")]
        AN["POST /api/analyze<br/>analysis.py: analyze_document"]
        LLM["llm_client.py<br/>request_gemini_review → _send_to_gemini"]
        VER["verifier.py<br/>word-for-word quote check + location"]
        FB["fallbacks.py<br/>labelled 'Needs human review'"]
    end
    G[("Google Gemini API")]
    UI -- "CV files" --> UP --> MEM
    UI -- "job + document_id" --> AN
    AN --> MEM
    AN --> LLM -- "requirements + extracted CV text" --> G
    G -- "structured JSON" --> LLM
    AN --> VER
    AN --> FB
    AN -- "review + provenance" --> UI
```

1. **Upload (no AI).** The browser sends CV files to `POST /api/documents`. `backend/documents.py` checks
   the extension **and the file's real bytes**, enforces the size/page limits, and extracts the text with
   `pypdf` (PDF), `python-docx` (DOCX) or plain decoding (TXT). The text is kept only in server memory and
   returned to the browser as a preview.
2. **Confirm (no AI).** The interviewer reviews the requirements and CV previews and ticks two
   confirmations before anything is analysed.
3. **Analyse (the only AI step).** For each CV the browser calls `POST /api/analyze` with the job and a
   `document_id`. `backend/analysis.py::analyze_document` calls
   **`backend/llm_client.py::request_gemini_review`**, which builds the prompt from the interviewer's
   requirements plus the extracted CV text. **`_send_to_gemini`** then makes the actual call
   (`google-genai` → `client.models.generate_content`): **one request per CV**.
4. **Verify (no AI).** `backend/verifier.py` searches for every quote word-for-word in the extracted text
   and derives the page/line/paragraph location from the match. Unverifiable quotes are discarded.
5. **Fallback (no AI).** Anything missing, invalid or unverifiable becomes a labelled fallback from
   `backend/fallbacks.py`: status **Needs human review**, `provider: "fallback"`, plus a safe reason.
6. **Review.** The UI shows every result with its provenance, and a **"How this review was produced"**
   panel for each CV.

The browser never contacts Gemini and never sees the API key. The server sends a Content-Security-Policy
(`connect-src 'self'`) that blocks the page from connecting to any other host.

### Provenance returned with every result

Each requirement result (`RequirementResult` in `backend/models.py`) includes:

| Field | Meaning |
|---|---|
| `provider` | `"gemini"` only if Gemini returned this item **and** it passed validation; otherwise `"fallback"` |
| `model` | The configured Gemini model, set only when `provider == "gemini"` |
| `fallback_reason` | `{code, message}`: a safe, plain-language reason (never exception text, keys or provider details) |
| `citation_verified` / `citation_check` | Whether the quote was found word-for-word (`verified`, `failed`, `not_applicable`) |
| `excerpt` + `location` | CV-sourced text and a server-derived location (`Page 2`, `Lines 14–15`, `Paragraph 9 · under "Experience"`) |
| `explanation_source` | `"gemini"` (AI-generated) or `"trace_fallback"` (fixed TRACE wording) |
| `question_source` | `"gemini"`, `"trace_template"` or `"none"` |

Each CV review also has a `provenance` block. It records: `gemini_called`, `gemini_succeeded`, `model`,
the review-level `fallback_reason`, counts of Gemini vs fallback items, and verified vs rejected quotes.
It also names the route and function that called Gemini.

### When fallbacks are used

`backend/fallbacks.py` contains **no per-candidate answers**. It produces one conservative result:
"Needs human review", with no quote and no claim either way. Its question is a neutral TRACE template.

| `fallback_reason.code` | When |
|---|---|
| `offline_mode` | `TRACE_PROVIDER=fallback`: AI switched off, Gemini not called |
| `gemini_not_configured` | No `GEMINI_API_KEY`: Gemini not called |
| `gemini_timeout` | No answer within `GEMINI_TIMEOUT_SECONDS` (hard deadline, including retries) |
| `gemini_unavailable` | Network error, HTTP 429/5xx after retries, or any unexpected SDK error |
| `gemini_rejected` | HTTP 4xx such as a bad key, unknown model or no permission |
| `invalid_model_output` | The reply was not the required JSON structure |
| `item_missing` | Gemini's reply skipped this requirement |
| `invalid_item` | Unknown status, empty explanation, or "found"/"unclear" without a quote |
| `citation_not_verified` | Gemini's quote is not in the extracted CV text, so it is hidden |
| `excerpt_too_short` | Quote shorter than 3 words, too weak to count as evidence |

The hand-written answers for the six synthetic CVs that used to live in `fallbacks.py` were moved to
`data/demo/reference_labels.json`. They are used **only by automated tests**.

---

## Supported files, limits and privacy

| | |
|---|---|
| **File types** | **PDF** with selectable text (`pypdf`), **DOCX** (`python-docx`), **TXT** (UTF-8 or UTF-16) |
| **Not supported** | `.doc`, `.rtf`, `.odt`, images, scanned PDFs (no OCR), password-protected PDFs |
| **Size limits** | 5 MB per file (`TRACE_MAX_FILE_MB`); 10 files per upload; 20 CVs in memory; 30 PDF pages; 60,000 extracted characters; 25 MB uncompressed DOCX content |
| **Validation** | Done on the server: allowed extension **and** matching file signature (`%PDF-` / ZIP containing `word/document.xml` / decodable text without binary bytes). The browser check is only a convenience. |
| **Citation locations** | PDF → page number. TXT → line number. DOCX → paragraph number, plus heading only when Word heading styles are used. TRACE never invents page numbers or sections it cannot read reliably. |
| **Storage** | CVs are parsed in memory and never written to disk by TRACE. Extracted text is kept in a process-local store for up to 60 minutes (`TRACE_DOCUMENT_TTL_SECONDS`), until **Remove**, or until the server restarts. Starlette may spool an upload larger than 1 MB to an OS temporary file while it is received; TRACE closes every upload when the request ends, which deletes that file. |
| **Sent to Gemini** | Only when Gemini is configured: the job title, requirements and the extracted CV text, sent by the server. |
| **Logging** | Only opaque document IDs, file types, sizes, counts, timings and reason codes. Never CV text, filenames, names, emails, phone numbers, notes, prompts or keys. |
| **Notes** | "Your notes" stay in the browser tab only. They are not sent to Gemini and not stored on the server. |
| **Secrets** | `GEMINI_API_KEY` is read from `.env` / the environment on the server. `.env` is gitignored and never returned by any endpoint. |

---

## Running TRACE locally

Requirements: **Python 3.10+** (tested with 3.14) and **Node.js 20.19+ or 22.12+** (needed by Vite 8; tested
with Node 24).

### 1. Backend setup

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env    # then edit .env and add your GEMINI_API_KEY
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env           # then edit .env and add your GEMINI_API_KEY
```

Without a key TRACE still runs. Every result is then a clearly labelled fallback.

### 2. Build the frontend (once, and after frontend changes)

```bash
cd frontend
npm install
npm run build        # type-checks, then writes the production build to frontend/dist/
cd ..
```

### 3. Start the server and open the app

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. FastAPI serves the built React app and the API from the same origin.
Restart the server after rebuilding the frontend. API docs are at http://127.0.0.1:8000/docs.

### Frontend development mode (hot reload)

Run the backend as above. Then, in a second terminal:

```bash
cd frontend
npm run dev          # http://localhost:5173, which forwards /api/* to http://127.0.0.1:8000
```

### Tests

```bash
python -m pytest                 # backend (from the project root): no network; Gemini is replaced by a local fake
cd frontend
npm test                         # frontend logic tests (Vitest)
npm run build                    # type-check + production build
cd ..
```

Optional live check against the real Gemini API. It uses fictional demo data only, needs a key in
`.env`, and is skipped by default:

```powershell
$env:TRACE_LIVE_TESTS="1"; python -m pytest tests/test_live_gemini.py -v
```

---

## Using the workbench

1. **Job requirements.** Enter a job title, then add, edit, reorder or remove up to 12 requirements.
   You can also paste a list (one per line, optional `Label: description`).
2. **Candidate CVs.** Drag and drop or choose PDF/DOCX/TXT files. Each CV shows its filename, size,
   page/line/paragraph count, how citations will be located, any extraction warnings, and an
   **exact preview of the extracted text**. You can rename the label (e.g. "Candidate A"), **Replace**
   the file or **Remove** it. Rejected files say what went wrong and what to do.
3. **Confirm & start.** Review everything. The screen states exactly what will be sent to Gemini (or
   that AI is off). Tick both confirmations, then start.
4. **Review evidence.** For each CV:
   - **How this review was produced** shows extraction method, whether Gemini was called (route +
     function), quotes verified/rejected, and the Gemini vs fallback counts.
   - **Evidence Coverage** shows the formula with the real numbers and what the figure does *not* mean.
   - **Requirement cards** separate:
     - the **CV quote** (verified, with location and "Show this in the CV text");
     - the **explanation**, either *written by Gemini* or a *TRACE fallback notice, not AI*;
     - the optional question.
   - **CV text as extracted** highlights the selected quote. **Your notes** hold your own notes
     (copy/download). **Hand over to a human reviewer** creates a handover packet.

### Optional synthetic demo mode

In step 1, **Load synthetic demo** loads the fictional job (5 requirements) and three fictional CVs
(C-01, C-02, C-06), all clearly labelled *Synthetic demo data*. They are analysed **live through the same
path** as uploaded files: no stored answers are used. Sample files to try the upload flow (6 × TXT,
1 × PDF, 1 × DOCX) are in `data/demo/cvs/`.

### Suggested live-demo run of show (≈5 minutes)

1. **Scope and Transparency (1 min).** Point to the Transparency banner, the "AI on: Gemini" status
   (called by the server) and the privacy notice. TRACE does not rank, score or shortlist.
2. **User-controlled input (1 min).** Load the demo, then paste an extra requirement. In step 2,
   upload `data/demo/cvs/C-04_Carlos_Rivera_SYNTHETIC.pdf`, open its preview and give it a neutral label.
   Upload a renamed file to show a server-side rejection with recovery advice.
3. **Live AI with provenance (1.5 min).** Confirm and start. Open "How this review was produced".
   Show a verified quote with its page/line, use "Show this in the CV text", and point out the
   *Explanation written by Gemini* label.
4. **Coverage and missing evidence (0.5 min).** Read the formula and the "what it does not mean" text.
   Show a "No evidence found in CV" card and its "not proof" wording.
5. **Fallback and human handover (1 min).** Restart the server in fallback mode and run again: every card
   shows *Needs human review · Fallback · not AI* and its reason. Click **Hand over to a human reviewer**.
   PowerShell: `$env:TRACE_PROVIDER="fallback"; python -m uvicorn backend.main:app --port 8000`
   (macOS/Linux: `TRACE_PROVIDER=fallback python -m uvicorn backend.main:app --port 8000`).

---

## API summary

| Method & path | AI? | Purpose |
|---|---|---|
| `GET /api/health` | no | Status, AI configuration (no secrets), limits, privacy summary |
| `POST /api/documents` | no | Upload 1–10 CV files (multipart field `files`). Returns accepted documents (with extracted segments) and per-file rejections |
| `GET /api/documents/{id}` | no | Extracted text of a stored CV |
| `DELETE /api/documents/{id}` | no | Remove a CV from server memory |
| `POST /api/analyze` | **yes** | `{job: {title, requirements[]}, document_id}` → review with provenance. **The only route that can call Gemini** |
| `POST /api/demo/load` | no | Load the fictional demo job and CVs |
| `GET /api/personas` | no | The three fictional coursework personas |
| `POST /api/handover` | no | Build a human-handover packet (not stored) |

Errors are always `{"error": {"code", "message", "recovery"}}`, in plain language, without stack traces
or provider details.

---

## Project structure

```text
TRACE/
├── README.md
├── requirements.txt / requirements-dev.txt   # backend dependencies / + test tools
├── pytest.ini
├── .env.example                              # configuration template (copy to .env; never commit .env)
├── backend/
│   ├── main.py          # FastAPI routes, safe error handling, security headers, serves frontend/dist
│   ├── config.py        # environment configuration and limits
│   ├── models.py        # Pydantic schemas incl. provenance fields
│   ├── documents.py     # upload validation, PDF/DOCX/TXT extraction, in-memory store
│   ├── analysis.py      # orchestration: Gemini → validation → verification → fallback; coverage
│   ├── llm_client.py    # THE ONLY module that calls Gemini (request_gemini_review / _send_to_gemini)
│   ├── verifier.py      # word-for-word quote verification with offset mapping
│   ├── fallbacks.py     # labelled recovery results (no per-candidate answers)
│   └── demo.py          # optional synthetic demo mode
├── frontend/            # React 19 + TypeScript + Vite
│   ├── index.html, vite.config.ts, tsconfig.json, package.json
│   └── src/
│       ├── main.tsx, App.tsx
│       ├── api/         # client.ts (fetch wrapper, errors), types.ts (mirrors backend models)
│       ├── state/       # workflow.ts (reducer: steps, requirements, CVs, results, notes)
│       ├── pages/       # JobRequirementsPage, CandidateCvsPage, ConfirmPage, ReviewPage
│       ├── components/  # layout/, common/, job/, cv/, review/
│       ├── lib/         # requirements, status, highlight, files, format helpers
│       ├── styles/      # tokens, base, layout, components, review CSS
│       └── test/        # Vitest unit tests
├── data/
│   ├── synthetic_data.json        # fictional JD, 6 CVs (C-01..C-06), 3 personas
│   └── demo/
│       ├── cvs/                   # fictional sample files (TXT, PDF, DOCX) for upload demos
│       └── reference_labels.json  # test-only expected labels (moved out of fallbacks.py)
├── tests/
│   ├── conftest.py, helpers.py    # fixtures; fake Gemini; in-memory PDF/DOCX builders
│   ├── test_documents.py          # upload validation, extraction, storage, privacy
│   ├── test_verifier.py           # quote verification, locations, coverage formula
│   ├── test_analysis.py           # Gemini path, provenance, fallbacks, no stored answers, logging
│   ├── test_api.py                # health, requirement validation, safe errors, handover, personas
│   └── test_live_gemini.py        # optional live test (TRACE_LIVE_TESTS=1)
└── docs/
    ├── week5/ …                   # Week 5 deliverables (historical; describe the earlier architecture)
    ├── week6/ …                   # Week 6–7 deliverables
    └── legacy-ui/index-week6.html # archived Week 6 single-file UI (not served)
```

---

## Coursework documentation map

### Week 6–7 implementation support deliverables

1. **Three-stage onboarding flow:** [`docs/week6/three-stage-onboarding.md`](docs/week6/three-stage-onboarding.md)
2. **Feature choice board:** [`docs/week6/feature-choice-board.md`](docs/week6/feature-choice-board.md)
3. **Accessibility plan and WCAG 2.1 AA audit:** [`docs/week6/accessibility-plan.md`](docs/week6/accessibility-plan.md)
4. **Full test set with 32 labelled prompts:** [`docs/week6/labeled-test-prompts.md`](docs/week6/labeled-test-prompts.md)
5. **Implementation prompt log (Appendix A):** [`docs/week6/appendix-a-prompt-log.md`](docs/week6/appendix-a-prompt-log.md)

### Week 5 baseline deliverables

1. **Conversation flow:** [`docs/week5/conversation-flow.md`](docs/week5/conversation-flow.md)
2. **System architecture and trust boundaries:** [`docs/week5/system-architecture.md`](docs/week5/system-architecture.md). This is historical; the current architecture is described above.
3. **Shneiderman's 8 golden rules checklist:** [`docs/week5/shneiderman-checklist.md`](docs/week5/shneiderman-checklist.md)
4. **First genuine model response:** [`docs/week5/first-model-response.md`](docs/week5/first-model-response.md)
5. **Prompt log, weeks 3–5:** [`docs/week5/appendix-a-prompt-log.md`](docs/week5/appendix-a-prompt-log.md)

---

## Accessibility

- Status is shown three ways: text ("Found in CV"), a distinct icon shape, and a distinct border style
  (solid / dashed / dotted / double). It is never shown by colour alone (Persona P-02, deuteranopia).
- The colour palette (blue / amber / slate / purple) stays distinguishable with common colour-vision deficiencies.
- Semantic landmarks and a skip link. Every control is labelled, and errors are linked to their fields.
- Focus moves to the heading on each step change, which is also announced through a live region.
- The modal dialog is native `<dialog>`: focus is trapped and Esc closes it.
- Visible focus outlines, `prefers-reduced-motion` support, and a responsive layout from phone to wide desktop.

---

## Known limitations

- **No OCR.** Scanned or image-only PDFs are rejected. Pages without selectable text are flagged as
  warnings, and their content is not analysed.
- **PDF locations are page-level only.** Line positions and section names inside a PDF are not extracted
  reliably, so they are not shown. Text broken across lines by hyphenation can make a real quote fail
  verification. TRACE then shows it conservatively as *Needs human review*.
- **DOCX:** paragraph numbers only. There are no page numbers (they depend on Word's layout). Headers,
  footers, text boxes, footnotes, comments and nested tables are not read. Headings appear only when the
  document uses Word heading styles.
- **TXT:** UTF-8 or UTF-16 only. `.doc`, `.rtf` and `.odt` are not supported.
- **Absence can't be verified.** A Gemini "No evidence found in CV" has no quote to check. TRACE labels
  it accordingly and asks the interviewer to confirm.
- **The AI's judgement is not verified, only its quotes.** Whether evidence is "found" or "unclear" is
  Gemini's interpretation, and it is labelled as AI-generated.
- **Single-user prototype.** The in-memory store belongs to one server process. It is shared by every
  browser tab on that server and is cleared on restart. Running several workers would not share it.
- **Provider availability.** During development the configured model sometimes returned HTTP 503. TRACE
  retries briefly; persistent failures become labelled fallbacks.
- **Prompt injection.** CV text is delimited and marked as data, and every quote is verified, but injected
  instructions cannot be ruled out completely.
- **Personal data.** When Gemini is on, extracted CV text is sent to Google. No redaction is applied,
  which is why only fictional CVs may be used.
- **Request size guard.** The early upload-size check uses the `Content-Length` header. Per-file limits
  are always enforced while reading.
- **Testing scope.** Frontend tests cover logic (parsing, validation, highlighting, reducer), not rendered
  components. No automated accessibility audit and no screen-reader trial have been performed.

## Tasks requiring human action

1. Recording the 5-minute demonstration video and submitting the project to the course portal.
2. Providing your own `GEMINI_API_KEY` in `.env` on any machine where you run TRACE.
3. Screen-reader trials (e.g. NVDA on Windows, VoiceOver on macOS) with assistive technology.
