# TRACE — Appendix A: Engineering Prompt Log (Week 3–5 Baseline)

This appendix records the progression of development prompts, tool usage, and design modifications for Weeks 3, 4, and 5.

---

## Historical Log Summary

### Week 3: Project Ideation & Scope Boundary Establishment
- **Tool:** Conceptual design & specification drafting.
- **Focus:** Defining TRACE as a post-ATS decision-support tool. Bounding out automated candidate ranking, scoring, or automated rejection.
- **Output:** Approved project plan, core HAI principle identification (Transparency), and synthetic persona definitions (`P-01 Noor`, `P-02 David`, `P-03 Priya`).

### Week 4: Offline Prototype & Citation Verification Architecture
- **Tool:** HTML5/CSS rapid prototyping and Python citation verifier design.
- **Focus:** Demonstrating Shneiderman's 8 Golden Rules and creating the offline prototype baseline (`TRACE_Week4_Check-in_Demo.html`).
- **Output:** Offline prototype with synthetic candidates `C-01` through `C-06`, verbatim citation extraction concept, and human handover wireframes.

### Week 5: Connected Backend & First Verified Model Call
- **Tool:** Python FastAPI, Pydantic, Uvicorn, and official Google Gemini API integration.
- **Focus:** Establishing the server-side API key trust boundary, building `/api/evaluate` and `/api/coverage` endpoints, and executing the first verified live model call.
- **Output:** Fully functional local backend passing all automated unit and integration tests.
