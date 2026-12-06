import { useRef } from "react";
import type { ErrorInfo } from "../../api/client";
import { ACCEPT_ATTRIBUTE } from "../../lib/files";
import { describeDocument, FILE_TYPE_LABEL } from "../../lib/format";
import type { CandidateDoc } from "../../state/workflow";
import { ErrorAlert, Spinner } from "../common/Alert";
import { Icon } from "../common/Icon";
import { TextPreview } from "./TextPreview";

export function DocumentCard({
  candidate,
  position,
  busy,
  error,
  onLabelChange,
  onReplace,
  onRemove,
  onDismissError,
}: {
  candidate: CandidateDoc;
  position: number;
  busy: boolean;
  error?: ErrorInfo;
  onLabelChange: (label: string) => void;
  onReplace: (file: File) => void;
  onRemove: () => void;
  onDismissError: () => void;
}) {
  const { doc } = candidate;
  const replaceRef = useRef<HTMLInputElement>(null);
  const labelId = `cand-label-${doc.document_id}`;

  return (
    <li className="doc-card">
      <div className="doc-card__header">
        <span className={`file-badge file-badge--${doc.file_type}`}>{FILE_TYPE_LABEL[doc.file_type]}</span>
        <div className="doc-card__title">
          <p className="doc-card__filename" title={doc.filename}>
            <span className="visually-hidden">CV {position}: </span>
            {doc.filename}
          </p>
          <p className="doc-card__meta">{describeDocument(doc)}</p>
        </div>
        {doc.is_demo && <span className="tag tag--demo">Synthetic demo data</span>}
      </div>

      <div className="doc-card__label-field">
        <label htmlFor={labelId} className="field-label">
          Label shown in the review
        </label>
        <input
          id={labelId}
          className="input"
          value={candidate.label}
          maxLength={60}
          onChange={(e) => onLabelChange(e.target.value)}
          aria-describedby={`${labelId}-hint`}
        />
        <p id={`${labelId}-hint`} className="hint">
          Tip: a neutral label such as "Candidate A" helps reduce bias. This label stays in your browser.
        </p>
      </div>

      <p className="doc-card__location">
        <Icon name="info" size={15} /> {doc.location_support}
      </p>

      {doc.warnings.map((w, i) => (
        <p key={i} className="doc-card__warning">
          <Icon name="warning" size={15} /> {w}
        </p>
      ))}

      <details className="doc-card__preview">
        <summary>
          Preview the extracted text <span className="hint">(exactly what TRACE will analyse)</span>
        </summary>
        <TextPreview doc={doc} />
      </details>

      {error && <ErrorAlert error={error} title="The replacement file was not accepted" onDismiss={onDismissError} />}

      <div className="doc-card__actions">
        {busy ? (
          <Spinner label="Replacing…" />
        ) : (
          <>
            <button type="button" className="btn btn--secondary btn--small" onClick={() => replaceRef.current?.click()}>
              <Icon name="refresh" size={15} /> Replace file
            </button>
            <button type="button" className="btn btn--danger-ghost btn--small" onClick={onRemove}>
              <Icon name="trash" size={15} /> Remove
              <span className="visually-hidden"> {doc.filename}</span>
            </button>
          </>
        )}
        <input
          ref={replaceRef}
          type="file"
          accept={ACCEPT_ATTRIBUTE}
          className="visually-hidden"
          tabIndex={-1}
          aria-hidden="true"
          onChange={(e) => {
            const file = e.target.files?.[0];
            e.target.value = "";
            if (file) onReplace(file);
          }}
        />
      </div>
    </li>
  );
}
