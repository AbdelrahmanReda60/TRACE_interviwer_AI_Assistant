import type { Dispatch, RefObject } from "react";
import type { HealthInfo } from "../api/types";
import { Icon } from "../components/common/Icon";
import { SourceTag } from "../components/common/SourceTag";
import { plural } from "../lib/format";
import type { Action, Step, WorkflowState } from "../state/workflow";

export function ConfirmPage({
  state,
  dispatch,
  headingRef,
  ai,
  onEdit,
  onStart,
}: {
  state: WorkflowState;
  dispatch: Dispatch<Action>;
  headingRef: RefObject<HTMLHeadingElement | null>;
  ai: HealthInfo["ai"] | null;
  onEdit: (step: Step) => void;
  onStart: () => void;
}) {
  const { requirements: reqConfirmed, synthetic } = state.confirmations;
  const canStart = reqConfirmed && synthetic && state.documents.length > 0;
  const geminiOn = !!ai?.gemini_configured;

  return (
    <section className="page-section" aria-labelledby="step-heading">
      <div className="page-section__intro">
        <h1 id="step-heading" ref={headingRef} tabIndex={-1} className="page-title">
          Step 3 · Confirm and start the analysis
        </h1>
        <p className="lead">Check what will be analysed, and how, before anything is sent for analysis.</p>
      </div>

      <div className="confirm-grid">
        <div className="card">
          <div className="card__head">
            <h2 className="card__title">Job: {state.jobTitle.trim()}</h2>
            <button type="button" className="link-button" onClick={() => onEdit("job")}>
              Edit
            </button>
          </div>
          <ol className="summary-list">
            {state.requirements.map((r) => (
              <li key={r.id}>
                <strong>{r.label.trim()}</strong>
                {r.description.trim() && <span className="hint"> · {r.description.trim()}</span>}
              </li>
            ))}
          </ol>
        </div>
        <div className="card">
          <div className="card__head">
            <h2 className="card__title">{plural(state.documents.length, "CV")}</h2>
            <button type="button" className="link-button" onClick={() => onEdit("cvs")}>
              Edit
            </button>
          </div>
          <ul className="summary-list">
            {state.documents.map(({ doc, label }) => (
              <li key={doc.document_id}>
                <strong>{label}</strong> <span className="hint">· {doc.filename}</span>
                {doc.is_demo && <span className="tag tag--demo tag--tiny">Synthetic demo</span>}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <section className={`ai-plan ai-plan--${geminiOn ? "on" : "off"}`} aria-labelledby="ai-plan-title">
        <h2 id="ai-plan-title" className="ai-plan__title">
          {geminiOn ? <SourceTag kind="ai" /> : <SourceTag kind="fallback" />}
          What will happen when you press Start
        </h2>
        {geminiOn ? (
          <ol className="ai-plan__steps">
            <li>
              Your browser asks the TRACE server to analyse each CV (<code>POST /api/analyze</code>, one request per
              CV). It sends the job and a CV ID, not the file again.
            </li>
            <li>
              For each CV, the TRACE server sends your {plural(state.requirements.length, "requirement")} and the CV's
              extracted text to <strong>Google Gemini ({ai?.model})</strong>. That is one AI request per CV.
            </li>
            <li>
              TRACE checks every quote Gemini returns against the CV text. Anything that cannot be verified is shown as{" "}
              <em>Needs human review</em>, labelled as a fallback.
            </li>
            <li>You review the evidence. TRACE does not rank, score or recommend anyone.</li>
          </ol>
        ) : (
          <p>
            <strong>Gemini is not available on this server</strong>
            {ai?.provider_mode === "fallback" ? " (fallback mode is switched on)" : " (no API key is configured)"}. No
            AI analysis will run. Every requirement will be marked <em>Needs human review</em>, clearly labelled as a
            TRACE fallback. You can still read each CV and take notes.
          </p>
        )}
      </section>

      <fieldset className="card confirm-checks">
        <legend className="card__title">Before you start</legend>
        <label className="checkbox">
          <input
            type="checkbox"
            checked={reqConfirmed}
            onChange={(e) => dispatch({ type: "setConfirmation", key: "requirements", value: e.target.checked })}
          />
          <span>I have reviewed these requirements. They are job-related and describe what I want evidence for.</span>
        </label>
        <label className="checkbox">
          <input
            type="checkbox"
            checked={synthetic}
            onChange={(e) => dispatch({ type: "setConfirmation", key: "synthetic", value: e.target.checked })}
          />
          <span>These CVs are fictional or synthetic. They contain no real personal data.</span>
        </label>
      </fieldset>

      <div className="page-actions">
        <button type="button" className="btn btn--secondary" onClick={() => onEdit("cvs")}>
          <Icon name="arrowLeft" size={16} /> Back to CVs
        </button>
        <div className="page-actions__end">
          {!canStart && <span className="hint">Tick both boxes to continue.</span>}
          <button type="button" className="btn btn--primary btn--large" onClick={onStart} disabled={!canStart}>
            {geminiOn ? "Start analysis" : "Start (fallback only)"} <Icon name="arrowRight" size={16} />
          </button>
        </div>
      </div>
    </section>
  );
}
