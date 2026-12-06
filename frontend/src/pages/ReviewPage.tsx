import { useMemo, useState, type Dispatch, type RefObject } from "react";
import type { RequirementResult } from "../api/types";
import { Alert, ErrorAlert, Spinner } from "../components/common/Alert";
import { Icon } from "../components/common/Icon";
import { PrivacyNotice, SourceLegend } from "../components/layout/Notices";
import { CandidateList } from "../components/review/CandidateList";
import { EvidenceCoverageCard } from "../components/review/EvidenceCoverageCard";
import { HandoverDialog, type HandoverTarget } from "../components/review/HandoverDialog";
import { HowProducedPanel } from "../components/review/HowProducedPanel";
import { NotesPanel } from "../components/review/NotesPanel";
import { RequirementResultCard } from "../components/review/RequirementResultCard";
import { SourceViewer } from "../components/review/SourceViewer";
import { toJobPayload } from "../lib/requirements";
import { handoverKey, type Action, type WorkflowState } from "../state/workflow";

export function ReviewPage({
  state,
  dispatch,
  headingRef,
  onRetry,
  onRerunAll,
  onEditSetup,
}: {
  state: WorkflowState;
  dispatch: Dispatch<Action>;
  headingRef: RefObject<HTMLHeadingElement | null>;
  onRetry: (documentId: string) => void;
  onRerunAll: () => void;
  onEditSetup: () => void;
}) {
  const [highlight, setHighlight] = useState<{ docId: string; requirementId: string } | null>(null);
  const [handoverTarget, setHandoverTarget] = useState<HandoverTarget | null>(null);

  const selected = state.documents.find((d) => d.doc.document_id === state.selectedDocId) ?? state.documents[0];
  const entry = selected ? state.analyses[selected.doc.document_id] : undefined;
  const review = entry?.state === "done" ? entry.review : null;
  const job = state.analyzedJob;

  const counts = useMemo(() => {
    const values = Object.values(state.analyses);
    return {
      total: values.length,
      done: values.filter((e) => e.state === "done").length,
      errors: values.filter((e) => e.state === "error").length,
      active: values.filter((e) => e.state === "running" || e.state === "queued").length,
    };
  }, [state.analyses]);

  const setupChanged =
    job !== null && JSON.stringify(toJobPayload(state.jobTitle, state.requirements)) !== JSON.stringify(job);

  const highlightedItem: RequirementResult | undefined =
    review && highlight && highlight.docId === review.document_id
      ? review.items.find((i) => i.requirement_id === highlight.requirementId)
      : undefined;

  if (!selected || !job) {
    return (
      <section className="page-section" aria-labelledby="step-heading">
        <h1 id="step-heading" ref={headingRef} tabIndex={-1} className="page-title">
          Step 4 · Review evidence
        </h1>
        <p className="empty-state">Nothing has been analysed yet. Add requirements and CVs first.</p>
      </section>
    );
  }

  const candidateLabel = selected.label.trim() || selected.doc.filename;

  return (
    <section className="page-section page-section--wide" aria-labelledby="step-heading">
      <div className="review-head">
        <div>
          <h1 id="step-heading" ref={headingRef} tabIndex={-1} className="page-title">
            Step 4 · Review evidence
          </h1>
          <p className="lead">
            {job.title} · {job.requirements.length} requirements · {state.documents.length} CVs
          </p>
        </div>
        <div className="review-head__actions">
          <button type="button" className="btn btn--secondary" onClick={onEditSetup}>
            Edit setup
          </button>
          <button type="button" className="btn btn--secondary" onClick={onRerunAll} disabled={counts.active > 0}>
            <Icon name="refresh" size={16} /> Re-run analysis
          </button>
        </div>
      </div>

      <div role="status" aria-live="polite" className="review-progress">
        {counts.active > 0 ? (
          <Spinner label={`Analysing CVs: ${counts.done + counts.errors} of ${counts.total} finished…`} />
        ) : (
          <span>
            <Icon name="found" size={16} /> Analysis finished for {counts.done} of {counts.total} CVs
            {counts.errors > 0 ? ` (${counts.errors} with errors)` : ""}.
          </span>
        )}
      </div>

      {setupChanged && (
        <Alert tone="warning" title="Your requirements changed after this analysis">
          <p>
            The results below use the earlier version. Go to Confirm and start again to analyse with your changes.
          </p>
        </Alert>
      )}

      <SourceLegend />
      <PrivacyNotice />

      <div className="review-layout">
        <CandidateList
          documents={state.documents}
          analyses={state.analyses}
          selectedId={selected.doc.document_id}
          onSelect={(id) => dispatch({ type: "selectDoc", id })}
        />

        <div className="review-main" aria-labelledby="candidate-heading">
          <div className="candidate-head">
            <h2 id="candidate-heading" className="candidate-head__title">
              {candidateLabel}
            </h2>
            <p className="hint">
              <code>{selected.doc.filename}</code>
              {selected.doc.is_demo && <span className="tag tag--demo tag--tiny">Synthetic demo data</span>}
            </p>
          </div>

          {!entry && (
            <Alert tone="info" title="This CV has not been analysed with the current setup">
              <button type="button" className="btn btn--primary btn--small" onClick={() => onRetry(selected.doc.document_id)}>
                Analyse this CV
              </button>
            </Alert>
          )}
          {(entry?.state === "queued" || entry?.state === "running") && (
            <div className="loading-card">
              <Spinner
                label={
                  entry.state === "queued"
                    ? "Waiting to start…"
                    : "The TRACE server is analysing this CV. With AI on, this usually takes 5–20 seconds."
                }
              />
            </div>
          )}
          {entry?.state === "error" && (
            <ErrorAlert
              error={entry.error}
              title="This CV could not be analysed"
              action={
                <button type="button" className="btn btn--secondary btn--small" onClick={() => onRetry(selected.doc.document_id)}>
                  <Icon name="refresh" size={15} /> Try again
                </button>
              }
            />
          )}

          {review && (
            <>
              <HowProducedPanel review={review} requirementCount={job.requirements.length} />
              <EvidenceCoverageCard coverage={review.coverage} />
              <h3 className="section-title">Requirement by requirement</h3>
              <div className="result-list">
                {review.items.map((item) => {
                  const key = handoverKey(review.document_id, item.requirement_id);
                  return (
                    <RequirementResultCard
                      key={item.requirement_id}
                      item={item}
                      requirement={job.requirements.find((r) => r.id === item.requirement_id)}
                      isSelected={highlightedItem?.requirement_id === item.requirement_id}
                      handoverId={state.handovers[key]?.handoverId}
                      onShowInCv={() => setHighlight({ docId: review.document_id, requirementId: item.requirement_id })}
                      onAddQuestion={() =>
                        dispatch({
                          type: "appendNote",
                          docId: review.document_id,
                          text: `• [${item.requirement_label}] ${item.suggested_question} (${item.question_source === "gemini" ? "suggested by Gemini" : "TRACE template"})`,
                        })
                      }
                      onHandover={() => setHandoverTarget({ candidateLabel, item })}
                    />
                  );
                })}
              </div>
            </>
          )}
        </div>

        <aside className="review-side" aria-label="CV text and your notes">
          <SourceViewer doc={selected.doc} label={candidateLabel} location={highlightedItem?.location ?? null} />
          <NotesPanel
            label={candidateLabel}
            value={state.notes[selected.doc.document_id] ?? ""}
            onChange={(text) => dispatch({ type: "setNote", docId: selected.doc.document_id, text })}
          />
        </aside>
      </div>

      <HandoverDialog
        target={handoverTarget}
        onClose={() => setHandoverTarget(null)}
        onCreated={(handoverId) => {
          if (handoverTarget && review) {
            dispatch({
              type: "recordHandover",
              key: handoverKey(review.document_id, handoverTarget.item.requirement_id),
              handoverId,
            });
          }
        }}
      />
    </section>
  );
}
