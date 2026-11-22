# TRACE — Feature Choice Board (Week 6–7)

The Feature Choice Board defines 9 key capabilities of the TRACE interviewer workbench, mapping each to its user persona, its level on the Human-AI Interaction (HAI) Principle Ladder, and its architectural designation (Core vs. Optional).

---

## Feature Choice Matrix

| # | Feature Name | What It Does | Target Persona | HAI Principle Ladder Level | Designation |
|---|---|---|---|---|---|
| **1** | **Verbatim Citation & Source-Span Verifier** | Verifies that every quoted excerpt cited by the AI matches the candidate's raw CV text word-for-word. Rejects hallucinations and withholds unverified claims. | **P-02 (David — Engineering Team Lead)**: Demands technical grounding and refuses unverified assertions. | **Level 4: Explainability & Grounding** | **Core** |
| **2** | **Three-State Evidence Classification** | Classifies requirement findings strictly as **Found**, **Unclear**, or **No evidence found in CV**, using redundant text labels, icons, and patterns for colorblind accessibility. | **P-02 (David — Deuteranopia)**: Relies on text and shape redundancy rather than color alone to distinguish status. | **Level 2: Transparent Feedback** | **Core** |
| **3** | **Missing Text Rule Guardrail** | Explicitly displays the safeguard notice: *"Missing CV text is not proof that the candidate lacks the skill. It indicates absent documentation in the supplied CV."* | **P-03 (Priya — Junior HR Coordinator)**: Needs explicit guardrails against unfairly penalizing candidates with brief CVs. | **Level 1: Scope & Boundaries** | **Core** |
| **4** | **Evidence Coverage Calculator** | Computes $(\text{Found} \div \text{Total}) \times 100\%$ alongside an explicit formula breakdown and prominent disclaimer that this is NOT a fit score or candidate ranking. | **P-01 (Noor — Senior HR Recruiter)**: Requires a clear documentation metric to track review completeness without automated ranking. | **Level 3: Decision Support** | **Core** |
| **5** | **Neutral Interview Question Generator** | Suggests optional, non-leading, job-related probing questions tailored to the confirmed evidence or documented gaps. | **P-01 (Noor — Recruiter)** & **P-03 (Priya — Junior HR)**: Provides interview questions grounded in job criteria. | **Level 3: Decision Support** | **Core** |
| **6** | **Question Accept / Edit / Discard Controls** | Empowers the interviewer to accept questions into the scratchpad, edit wording directly in a dialog, or discard unhelpful suggestions. | **P-03 (Priya — Junior HR)**: Maintains editorial agency and learns how to formulate effective probing questions. | **Level 5: Human Agency & Control** | **Core** |
| **7** | **Human Handover Dossier & Audit Logger** | Allows the interviewer to suspend automated claims with one click, compiles a formal handover dossier with source CV spans, and logs to backend. | **All Personas (P-01, P-02, P-03)**: Preserves the critical safety boundary that humans make all hiring determinations. | **Level 5: Human Authority & Safety** | **Core** |
| **8** | **Deterministic Fallback Safeguard Trigger** | Provides a dedicated quick-action button and automatic recovery mechanism with approved, honest fallback copy when AI is unavailable or unverified. | **P-02 (David — Team Lead)**: Ensures uninterrupted workbench operation during live interviews even under network instability. | **Level 2: Reliability & Trust** | **Optional (Safeguard Utility)** |
| **9** | **Action Reversal / Undo Mechanism** | Provides a persistent floating notification bar allowing 1-click restoration of accidentally discarded questions or cleared scratchpad notes. | **P-03 (Priya — Junior HR)**: Reduces cognitive anxiety for novice users by making actions easily reversible. | **Level 5: Human Agency (Shneiderman R6)** | **Optional (UX Ergonomics)** |

---

## HAI Principle Ladder Level Definitions

- **Level 1 — Scope & System Boundaries:** The system explicitly defines what it does and does not do. Establishes that TRACE is post-ATS, non-decisional, and non-ranking.
- **Level 2 — Transparent & Informative Feedback:** The system communicates its internal states (Found / Unclear / Not found) honestly and without ambiguity. Status is never conveyed through color alone.
- **Level 3 — Decision Support (Not Decision Making):** The system summarizes evidence and calculates documentation completeness to assist human judgment, never replacing human decision authority.
- **Level 4 — Explainability & Grounding:** Every claim is paired with plain-language explanations, verbatim source excerpts, and document locations. Hallucinations are programmatically detected and filtered.
- **Level 5 — Human Agency, Control & Safety Handover:** The human operator retains full authority to edit notes, override recommendations, discard suggestions, and trigger a human handover whenever uncertainty arises.
