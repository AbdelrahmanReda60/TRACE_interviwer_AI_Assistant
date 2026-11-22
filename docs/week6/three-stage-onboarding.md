# TRACE — Three-Stage Onboarding Flow (Week 6–7)

## Executive Summary

The Three-Stage Onboarding model scaffolds human interaction with AI by progressing through:
1. **System Does It (Observation):** The system demonstrates a complete, transparent evidence review without requiring user input.
2. **Co-Pilot (Guided Practice):** The system guides the user through evaluating an ambiguous requirement with active prompts and explanatory tooltips.
3. **User Does It (Independent Agency):** The user operates autonomously across all candidates and criteria, with help, fallback, and human handover readily available on request.

---

## Stage Breakdown & Persona Journey

### 1. Stage 1: System Does It (Observation)

- **System Action:** On initial launch or when clicking "Run Stage 1 Demonstration", TRACE automatically selects Candidate `C-01` (Amira Hassan) and Requirement `req-python` (Python programming). It runs the evidence evaluation, displays the verified status (`Found`), quotes the exact CV excerpt (`"Built and maintained Python scripts for automated data extraction from vendor APIs, processing approximately 12,000 records daily"`), links to the source location (`Experience · p.1`), and displays the emerald verification badge (`✓ Citation verified: excerpt matched source CV text verbatim`).
- **When Transparency First Appears:** **Stage 1, second 1.** Transparency is front-and-center from the very first interaction. The user immediately observes that TRACE never outputs abstract ungrounded assertions; every claim is paired with a direct verbatim quote, its location in the source CV, and an explicit verification check against the raw document.
- **Persona Trajectories:**
  - **P-01 (Noor — Senior HR Recruiter, Novice AI):** Noor gains immediate clarity on what TRACE does. Because she is cautious about AI tools, seeing an automated example grounded strictly in the candidate's CV text alleviates fears of "black-box" decision making.
  - **P-02 (David — Engineering Team Lead, Intermediate AI, Deuteranopia):** David immediately inspects the status badge. He sees that the `Found` status is identified by a checkmark icon `✓`, an explicit text label (`Found in CV`), and high-contrast typography, avoiding reliance on green hue alone.
  - **P-03 (Priya — Junior HR Coordinator, Novice AI):** Priya learns the anatomy of an evidence review card without the anxiety of having to formulate prompts or make screening mistakes.

---

### 2. Stage 2: Co-Pilot (Guided Practice)

- **System Action:** TRACE prompts the interviewer: *"Now try evaluating an ambiguous requirement. Select Candidate C-02 (Ben Okafor) and Requirement 'Team collaboration'."* TRACE highlights the relevant selector controls. Upon evaluation, TRACE shows an **Unclear** status with amber border and warning icon `⚠️`.
- **Transparency in Action:** TRACE displays the excerpt: *"Authored weekly infrastructure status reports distributed to engineering leadership..."* and provides the explicit explanation:
  > *"The CV mentions reporting to leadership and on-call collaboration, but does not explicitly describe working within an agile software development team."*
  It presents a neutral follow-up question: *"Could you describe your experience participating in agile development rituals such as sprint planning or daily stand-ups?"* and guides the user to click **"Add to Notes"**.
- **Persona Trajectories:**
  - **P-01 (Noor):** Sees that TRACE does not reject a candidate when evidence is incomplete; instead, it empowers her to ask a targeted question during the interview.
  - **P-02 (David):** Validates that TRACE distinguishes between absence of evidence and ambiguous evidence, appreciating that the tool refrains from guessing.
  - **P-03 (Priya):** Practises accepting and customizing a suggested interview question, learning that all text added to the scratchpad remains fully editable by her.

---

### 3. Stage 3: User Does It (Independent Exploration with Safeguards)

- **System Action:** Scaffolding recedes. The interviewer freely selects any candidate (`C-01` through `C-06`) and any of the 5 criteria. All controls—including **Live AI Call**, **Trigger Fallback Safeguard**, **Hand Over to Human**, and **Interviewer Notes**—are active.
- **Persistent Safeguards Available on Demand:**
  - **Human Handover:** If an item is too complex, contradictory, or requires human policy interpretation, clicking "Hand Over to Human" compiles an audit dossier and halts AI claims.
  - **Safe Fallback:** If API limits or network issues occur, approved fallback copy guarantees zero hallucination.
  - **Undo Mechanism:** Floating undo bar allows immediate 1-click recovery from accidental note deletions or question discards.
- **Persona Trajectories:**
  - **P-01 (Noor):** Conducts thorough pre-interview checks at her own pace, relying on the Evidence Coverage bar to assess document completeness.
  - **P-02 (David):** Moves rapidly through candidates using keyboard shortcuts and high-contrast indicators, copying synthesized questions directly into the engineering interview rubric.
  - **P-03 (Priya):** Uses the interviewer scratchpad to draft structured interview guides, confident that TRACE will never automate hiring decisions or screen out applicants.
