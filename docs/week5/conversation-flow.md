# TRACE — Conversation Flow Diagram & Interaction Notes (Week 5 Deliverable A)

## Overview

TRACE provides structured, non-linear decision support for a human interviewer reviewing candidate CVs after ATS filtering. The interaction flow is designed to ensure that human authority is preserved at every step.

---

## Mermaid Conversation Flowchart

```mermaid
flowchart TD
    Start([Interviewer Opens TRACE]) --> ScopeBanner[Display Scope Guardrails & Post-ATS Boundary]
    ScopeBanner --> SelectCandidate[Select Candidate C-01 to C-06]
    SelectCandidate --> DisplayCV[Render Candidate Profile & Raw CV Text]
    DisplayCV --> SelectReq[Select Confirmed Job Requirement]
    
    SelectReq --> ActionChoice{Select Action}
    ActionChoice -->|Run Live AI Call| CallBackend[POST /api/evaluate to FastAPI]
    ActionChoice -->|Trigger Fallback| UseFallback[Load Verified Ground-Truth Fallback]
    ActionChoice -->|Request Handover| HandoverFlow[Open Human Handover Modal]

    CallBackend --> CheckAPI{API & Network Healthy?}
    CheckAPI -->|Timeout or Error| TriggerSafeFallback[Return Approved Fallback Notice]
    CheckAPI -->|Response Received| VerifyCitation{Verifier Checks Excerpt Against CV}

    VerifyCitation -->|Verbatim Match| VerifiedResult[Display Verified Claim + Excerpt + Source Location]
    VerifyCitation -->|Mismatch / Hallucination| WithholdClaim[Withhold Claim & Show Safe Fallback Warning]

    UseFallback --> FallbackResult[Display Safe Fallback Claim Clearly Labeled]
    TriggerSafeFallback --> FallbackResult

    VerifiedResult --> UserAction{Interviewer Decision}
    WithholdClaim --> UserAction
    FallbackResult --> UserAction

    UserAction -->|Accept Question| AppendNotes[Append Suggested Question to Notes Scratchpad]
    UserAction -->|Edit Question| EditModal[Edit Question Text & Append]
    UserAction -->|Discard Question| DiscardAction[Discard Question & Show Undo Bar]
    UserAction -->|Hand Over to Human| HandoverFlow

    HandoverFlow --> CompileDossier[POST /api/handover: Compile Audit Packet]
    CompileDossier --> HaltAutomation[Halt Automated Evaluation & Display Human Next Steps]

    AppendNotes --> FinalEvaluation([Human Interviewer Makes Final Hiring Decision])
    HaltAutomation --> FinalEvaluation
```

---

## Flow States and Recovery Paths

1. **Three Evidence States:**
   - **Found:** Direct verbatim evidence confirmed in CV.
   - **Unclear:** Evidence is indirect, ambiguous, or incomplete. Suggested neutral question helps probe the ambiguity.
   - **No evidence found in CV:** Explains that CV text does not mention the requirement. Explicitly notes this is *not* proof of lacking skill.
2. **Error Recovery & Fallback Copy:**
   If the Gemini API call exceeds 30 seconds or fails, TRACE immediately responds with approved fallback copy:
   > *"I couldn’t verify an answer from the selected CV and confirmed job requirements. I won’t guess. Review the source text, try again, or hand this item to the human interviewer."*
3. **Action Reversal:**
   Discarded questions or cleared notes trigger a floating notification bar with an **Undo** button.
