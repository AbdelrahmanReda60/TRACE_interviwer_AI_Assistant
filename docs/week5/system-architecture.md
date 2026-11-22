# TRACE — System Architecture & Trust Boundaries (Week 5 Deliverable B)

## Architecture Overview

TRACE utilizes a decoupled, secure client-server architecture with strict trust boundaries. Secret API keys are isolated on the server and are never transmitted to the browser or logged.

---

## Mermaid Architecture Diagram

```mermaid
flowchart LR
    subgraph Browser ["Client Trust Zone (Browser)"]
        UI[Interviewer Workbench UI<br>HTML5 / CSS / Vanilla JS]
        NotesState[Local Session State & Notes]
        UI <--> NotesState
    end

    subgraph Server ["Server Trust Zone (Local FastAPI Backend)"]
        API[FastAPI REST Router<br>backend/main.py]
        Config[Config & Env Loader<br>.env (gitignored)]
        Verifier[Citation Verifier Engine<br>backend/verifier.py]
        FallbackEngine[Deterministic Fallback Repo<br>backend/fallbacks.py]
        LLMClient[Gemini Client Handler<br>backend/llm_client.py]
        DataStore[(Synthetic Dataset<br>data/synthetic_data.json)]
        
        API --> Config
        API --> DataStore
        API --> Verifier
        API --> FallbackEngine
        API --> LLMClient
        LLMClient -.-> Verifier
    end

    subgraph External ["External AI Service (Google Cloud)"]
        GeminiAPI[Google Gemini API<br>Model: gemini-3.5-flash-lite]
    end

    UI -->|HTTP POST /api/evaluate<br>JSON Payload| API
    UI -->|HTTP GET /api/coverage/{id}| API
    UI -->|HTTP POST /api/handover| API
    LLMClient -->|Encrypted HTTPS Request<br>Authorization: Bearer Key| GeminiAPI
    GeminiAPI -->|Structured JSON Response| LLMClient
```

---

## Trust Boundaries & Security Safeguards

1. **API Key Isolation:**
   - `GEMINI_API_KEY` is loaded by `backend/config.py` from the local `.env` file or environment variables.
   - The key is **never** returned in API responses, logs, or static assets.
   - `.env` is explicitly listed in `.gitignore` to prevent accidental commits.
2. **Deterministic Source Verification:**
   - Raw candidate CV text in `data/synthetic_data.json` is treated as the single source of truth.
   - All AI-generated quotes pass through `verifier.py` to confirm that the text exists verbatim in the candidate's CV.
3. **No External Candidate Data Storage:**
   - TRACE uses fictional synthetic candidate profiles (`C-01` to `C-06`) exclusively. No personal applicant data is ingested or persisted to disk.
