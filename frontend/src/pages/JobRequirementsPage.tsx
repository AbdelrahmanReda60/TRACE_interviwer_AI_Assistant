import { useState, type Dispatch, type RefObject } from "react";
import type { ErrorInfo } from "../api/client";
import { ErrorAlert, Spinner } from "../components/common/Alert";
import { Icon } from "../components/common/Icon";
import { PasteRequirements } from "../components/job/PasteRequirements";
import { RequirementRow } from "../components/job/RequirementRow";
import { MAX_TITLE_CHARS, validateJob } from "../lib/requirements";
import type { Action, WorkflowState } from "../state/workflow";

export function JobRequirementsPage({
  state,
  dispatch,
  headingRef,
  maxRequirements,
  demoAvailable,
  demoBusy,
  demoError,
  onLoadDemo,
  onDismissDemoError,
  onNext,
}: {
  state: WorkflowState;
  dispatch: Dispatch<Action>;
  headingRef: RefObject<HTMLHeadingElement | null>;
  maxRequirements: number;
  demoAvailable: boolean;
  demoBusy: boolean;
  demoError: ErrorInfo | null;
  onLoadDemo: () => void;
  onDismissDemoError: () => void;
  onNext: () => void;
}) {
  const [showErrors, setShowErrors] = useState(false);
  const validation = validateJob(state.jobTitle, state.requirements, maxRequirements);
  const filled = state.requirements.filter((r) => r.label.trim() || r.description.trim()).length;

  const next = () => {
    if (validation.valid) onNext();
    else setShowErrors(true);
  };

  return (
    <section className="page-section" aria-labelledby="step-heading">
      <div className="page-section__intro">
        <h1 id="step-heading" ref={headingRef} tabIndex={-1} className="page-title">
          Step 1 · Job title and requirements
        </h1>
        <p className="lead">
          Write the requirements in your own words. TRACE looks for evidence of each one in every CV. Keep them
          job-related: TRACE never evaluates personal characteristics.
        </p>
      </div>

      {demoAvailable && (
        <div className="demo-card">
          <div>
            <p className="demo-card__title">
              <span className="tag tag--demo">Optional demo mode</span> Try TRACE with fictional data
            </p>
            <p className="hint">
              Loads a fictional job (5 requirements) and 3 synthetic CVs written for this course. They are analysed
              live, the same way as uploaded files. No stored answers are used.
            </p>
          </div>
          <button type="button" className="btn btn--secondary" onClick={onLoadDemo} disabled={demoBusy}>
            {demoBusy ? <Spinner label="Loading demo…" /> : "Load synthetic demo"}
          </button>
        </div>
      )}
      {demoError && <ErrorAlert error={demoError} title="The demo could not be loaded" onDismiss={onDismissDemoError} />}

      <div className="card">
        <label htmlFor="job-title" className="field-label">
          Job title
        </label>
        <input
          id="job-title"
          className="input input--large"
          value={state.jobTitle}
          maxLength={MAX_TITLE_CHARS}
          placeholder="e.g. Junior Software Developer"
          onChange={(e) => dispatch({ type: "setJobTitle", title: e.target.value })}
          aria-invalid={showErrors && validation.titleError ? true : undefined}
          aria-describedby={showErrors && validation.titleError ? "job-title-error" : undefined}
        />
        {showErrors && validation.titleError && (
          <p id="job-title-error" className="field-error">
            <Icon name="error" size={14} /> {validation.titleError}
          </p>
        )}
      </div>

      <div className="card">
        <div className="card__head">
          <h2 className="card__title">Requirements</h2>
          <span className="hint">
            {state.requirements.length} of {maxRequirements}
          </span>
        </div>
        <ol className="requirement-list">
          {state.requirements.map((req, index) => (
            <RequirementRow
              key={req.id}
              requirement={req}
              index={index}
              total={state.requirements.length}
              error={validation.requirementErrors[req.id]}
              showError={showErrors}
              onChange={(patch) => dispatch({ type: "updateRequirement", id: req.id, patch })}
              onRemove={() => dispatch({ type: "removeRequirement", id: req.id })}
              onMove={(direction) => dispatch({ type: "moveRequirement", id: req.id, direction })}
            />
          ))}
        </ol>
        {showErrors && validation.listError && (
          <p className="field-error" role="alert">
            <Icon name="error" size={14} /> {validation.listError}
          </p>
        )}
        <div className="card__actions">
          <button
            type="button"
            className="btn btn--secondary"
            onClick={() => dispatch({ type: "addRequirement" })}
            disabled={state.requirements.length >= maxRequirements}
          >
            <Icon name="plus" size={16} /> Add requirement
          </button>
        </div>
        <PasteRequirements
          remaining={Math.max(0, maxRequirements - filled)}
          onAdd={(items) => dispatch({ type: "addRequirements", items })}
        />
      </div>

      {showErrors && !validation.valid && (
        <p className="form-summary" role="alert">
          <Icon name="error" size={16} /> Fix the highlighted items before continuing.
        </p>
      )}
      <div className="page-actions">
        <span />
        <button type="button" className="btn btn--primary" onClick={next}>
          Next: add candidate CVs <Icon name="arrowRight" size={16} />
        </button>
      </div>
    </section>
  );
}
