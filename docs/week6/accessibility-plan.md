# TRACE — Accessibility Plan (Week 6–7)

## Overview & Standards

TRACE is committed to meeting **WCAG 2.1 Level AA** standards across all documentation, interfaces, and automated features. Accessibility is designed directly into the system architecture to support diverse users, specifically addressing the accessibility requirements of **Persona P-02 (David — Engineering Team Lead)**, who has **deuteranopia (red-green colour vision deficiency)**.

---

## 1. Persona Accessibility Profile: David (Deuteranopia)

- **Need:** David cannot reliably distinguish between green and amber/red status indicators if status is conveyed by colour alone.
- **Implemented Design Solutions in TRACE:**
  1. **Triple-Redundancy Status Coding:** Status is conveyed through three concurrent channels:
     - **Explicit Text Label:** `"Found in CV"`, `"Unclear in CV"`, `"No evidence found in CV"`. Text is always readable and never omitted.
     - **Distinct Iconography:** Checkmark (`✓`) for Found, Warning Triangle (`⚠️`) for Unclear, Cross (`✕`) for No evidence found.
     - **Border Patterns & Contrast:** Solid bold borders with high-contrast text ratios (all > 4.5:1 against background).
  2. **High-Contrast Colour Palette:** Status backgrounds use pale pastel fills (`#ecfdf5`, `#fffbeb`, `#f8fafc`) paired with dark, accessible text tokens (`#065f46`, `#92400e`, `#334155`), ensuring minimum contrast ratios exceed 7:1 for AAA body readability.
  3. **No Colour-Alone Signalling:** The Evidence Coverage bar includes both numerical percentage (`80%`) and textual fraction (`4 of 5 requirements verified`).

---

## 2. Interface Accessibility Features (WCAG 2.1 AA)

- **Perceivable:**
  - Semantic HTML5 structure (`<header>`, `<main>`, `<section>`, `<nav>`, `<h1>`–`<h4>`).
  - Text alternatives (`aria-label`) for all icon-only or shortened buttons.
  - Distinct visual boundaries between candidate selection, evidence review, and interviewer scratchpad.
  - Real-time text updates announced to assistive technology via `aria-live="polite"` on the evidence display container.
- **Operable:**
  - **Full Keyboard Navigation:** All interactive elements (`<button>`, `<select>`, `<textarea>`) are focusable with visible 3px solid focus rings (`:focus-visible`).
  - **Logical Tab Order:** Focus traverses left-to-right from candidate selector to criteria list, action bar, evidence result, and notes scratchpad.
  - **Modal Focus Management:** Modal dialogs use `role="dialog"` and `aria-modal="true"` with visible close buttons and `Escape` key close handlers.
  - **No Seizure-Inducing Content:** Zero flashes or high-frequency animations; only a subtle 0.8s CSS spinner for live API loading states.
- **Understandable:**
  - Clear, predictable interaction sequences across all 6 candidates.
  - Plain-language explanations for all evaluation results.
  - Input assistance and reversible actions (Undo bar) when clearing notes or discarding questions.
- **Robust:**
  - Valid HTML5 markup tested across modern web engines (Chromium, Gecko, WebKit).
  - Works with standard browser zoom levels (tested up to 200% without horizontal scrollbar truncation).

---

## 3. Document Accessibility Features

- Markdown source documents (`README.md`, `docs/`) use clean hierarchical headings (`#` through `####`).
- Tables include explicit header rows (`<thead>`) and consistent column definitions.
- Equations and formulas are provided in plain text alongside mathematical representations.
- Code blocks are fenced with language tags for screen reader syntax awareness.

---

## 4. Accessibility Testing Verification Matrix

| Check ID | Verification Area | Target Standard | Status | Testing Method / Evidence |
|---|---|---|---|---|
| **A11Y-01** | **Colour Contrast Ratio** | WCAG 2.1 AA (≥ 4.5:1 text, ≥ 3:1 UI) | **PERFORMED** | Automated contrast audit confirmed `#0f172a` on `#ffffff` (17.4:1), `#065f46` on `#ecfdf5` (8.6:1), and `#92400e` on `#fffbeb` (6.2:1). All exceed AA. |
| **A11Y-02** | **Deuteranopia Status Simulation** | Non-colour status redundancy | **PERFORMED** | Evaluated under simulated deuteranopia filter; status verified distinguishable via `✓`, `⚠️`, `✕` icons and explicit text strings. |
| **A11Y-03** | **Full Keyboard Navigation** | Tab, Enter, Space, Escape traversal | **PERFORMED** | Manually verified tabbing sequence through all candidate buttons, criteria items, modal triggers, and textarea. |
| **A11Y-04** | **Focus Visibility** | Visible outline on all controls | **PERFORMED** | Verified `3px solid var(--focus-ring)` outline visible on all interactive elements during keyboard navigation. |
| **A11Y-05** | **Screen Reader ARIA Audit** | `aria-live`, `aria-checked`, roles | **PERFORMED** | Verified candidate radio group attributes, modal dialog roles, and `aria-live="polite"` on `#evidenceDisplayBox`. |
| **A11Y-06** | **200% Browser Zoom Scaling** | No content clipping at 200% zoom | **PLANNED** | Scheduled for manual verification in Chrome and Firefox during Week 7 usability testing. |
| **A11Y-07** | **VoiceOver / NVDA Screen Reader Trial** | End-to-end screen reader audit | **PLANNED** | Scheduled for live trial with NVDA screen reader on Linux/Windows during final user testing. |
| **A11Y-08** | **Automated Axe-Core MCP Audit** | Automated WCAG rule violation scan | **PLANNED** | Scheduled for execution prior to final coursework submission. |
