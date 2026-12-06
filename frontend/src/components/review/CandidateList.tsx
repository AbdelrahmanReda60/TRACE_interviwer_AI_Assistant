import { shortProviderLabel } from "../../lib/status";
import type { AnalysisEntry, CandidateDoc } from "../../state/workflow";
import { Icon } from "../common/Icon";

function entryText(entry: AnalysisEntry | undefined): { text: string; tone: string } {
  if (!entry) return { text: "Not analysed", tone: "idle" };
  switch (entry.state) {
    case "queued":
      return { text: "Waiting…", tone: "idle" };
    case "running":
      return { text: "Analysing…", tone: "running" };
    case "error":
      return { text: "Error — see details", tone: "error" };
    case "done":
      return { text: `Done · ${shortProviderLabel(entry.review)}`, tone: entry.review.provenance.provider_summary };
  }
}

/** Candidates in upload order. Deliberately no scores, coverage or sorting here (no ranking). */
export function CandidateList({
  documents,
  analyses,
  selectedId,
  onSelect,
}: {
  documents: CandidateDoc[];
  analyses: Record<string, AnalysisEntry>;
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  return (
    <nav className="candidate-list" aria-label="Candidates">
      <h3 className="candidate-list__title">Candidates</h3>
      <p className="hint">Listed in upload order. TRACE does not rank candidates.</p>
      <ul>
        {documents.map(({ doc, label }) => {
          const status = entryText(analyses[doc.document_id]);
          const selected = doc.document_id === selectedId;
          return (
            <li key={doc.document_id}>
              <button
                type="button"
                className={`candidate-list__item${selected ? " candidate-list__item--selected" : ""}`}
                aria-current={selected ? "true" : undefined}
                onClick={() => onSelect(doc.document_id)}
              >
                <span className="candidate-list__label">{label}</span>
                <span className="candidate-list__file" title={doc.filename}>
                  {doc.filename}
                </span>
                <span className={`candidate-list__status candidate-list__status--${status.tone}`}>
                  {status.tone === "running" && <span className="spinner spinner--tiny" aria-hidden="true" />}
                  {status.tone === "error" && <Icon name="error" size={13} />}
                  {status.text}
                </span>
                {doc.is_demo && <span className="tag tag--demo tag--tiny">Synthetic demo</span>}
              </button>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
