import { useState, type Dispatch, type RefObject } from "react";
import { api, toErrorInfo, type ErrorInfo } from "../api/client";
import type { HealthInfo, UploadRejection } from "../api/types";
import { Alert, ErrorAlert } from "../components/common/Alert";
import { Icon } from "../components/common/Icon";
import { CvUploader } from "../components/cv/CvUploader";
import { DocumentCard } from "../components/cv/DocumentCard";
import { PrivacyNotice } from "../components/layout/Notices";
import { chunk, precheckFile } from "../lib/files";
import { plural } from "../lib/format";
import type { Action, WorkflowState } from "../state/workflow";

export function CandidateCvsPage({
  state,
  dispatch,
  headingRef,
  limits,
  modelLabel,
  onBack,
  onNext,
}: {
  state: WorkflowState;
  dispatch: Dispatch<Action>;
  headingRef: RefObject<HTMLHeadingElement | null>;
  limits: HealthInfo["limits"];
  modelLabel?: string;
  onBack: () => void;
  onNext: () => void;
}) {
  const [uploading, setUploading] = useState(false);
  const [rejections, setRejections] = useState<UploadRejection[]>([]);
  const [uploadError, setUploadError] = useState<ErrorInfo | null>(null);
  const [lastAccepted, setLastAccepted] = useState(0);
  const [replacing, setReplacing] = useState<Record<string, boolean>>({});
  const [replaceErrors, setReplaceErrors] = useState<Record<string, ErrorInfo>>({});
  const [showNextError, setShowNextError] = useState(false);

  const handleFiles = async (files: File[]) => {
    setUploadError(null);
    setLastAccepted(0);
    const local: UploadRejection[] = [];
    const valid: File[] = [];
    for (const file of files) {
      const problem = precheckFile(file, limits.max_file_mb, limits.allowed_extensions);
      if (problem) local.push(problem);
      else valid.push(file);
    }
    const serverRejections: UploadRejection[] = [];
    let accepted = 0;
    if (valid.length) {
      setUploading(true);
      try {
        for (const batch of chunk(valid, limits.max_files_per_upload)) {
          const result = await api.uploadDocuments(batch);
          if (result.accepted.length) dispatch({ type: "addDocuments", docs: result.accepted });
          accepted += result.accepted.length;
          serverRejections.push(...result.rejected);
        }
      } catch (err) {
        setUploadError(toErrorInfo(err));
      } finally {
        setUploading(false);
      }
    }
    setLastAccepted(accepted);
    setRejections([...local, ...serverRejections]);
    if (accepted) setShowNextError(false);
  };

  const handleRemove = (documentId: string) => {
    dispatch({ type: "removeDocument", id: documentId });
    void api.deleteDocument(documentId).catch(() => undefined); // already gone is fine
  };

  const handleReplace = async (documentId: string, file: File) => {
    setReplaceErrors(({ [documentId]: _, ...rest }) => rest);
    const problem = precheckFile(file, limits.max_file_mb, limits.allowed_extensions);
    if (problem) {
      setReplaceErrors((e) => ({ ...e, [documentId]: { code: problem.code, message: `${file.name}: ${problem.message}`, recovery: problem.recovery } }));
      return;
    }
    setReplacing((r) => ({ ...r, [documentId]: true }));
    try {
      const result = await api.uploadDocuments([file]);
      const doc = result.accepted[0];
      if (doc) {
        dispatch({ type: "replaceDocument", oldId: documentId, doc });
        void api.deleteDocument(documentId).catch(() => undefined);
      } else {
        const rej = result.rejected[0];
        setReplaceErrors((e) => ({
          ...e,
          [documentId]: { code: rej?.code ?? "rejected", message: `${file.name}: ${rej?.message ?? "The file was not accepted."}`, recovery: rej?.recovery ?? "" },
        }));
      }
    } catch (err) {
      setReplaceErrors((e) => ({ ...e, [documentId]: toErrorInfo(err) }));
    } finally {
      setReplacing(({ [documentId]: _, ...rest }) => rest);
    }
  };

  const next = () => {
    if (state.documents.length > 0) onNext();
    else setShowNextError(true);
  };

  return (
    <section className="page-section" aria-labelledby="step-heading">
      <div className="page-section__intro">
        <h1 id="step-heading" ref={headingRef} tabIndex={-1} className="page-title">
          Step 2 · Candidate CVs
        </h1>
        <p className="lead">
          Upload one or more CVs. Check the extracted text before you continue: it is exactly what TRACE will analyse.
        </p>
      </div>

      <PrivacyNotice variant="strong" modelLabel={modelLabel} ttlMinutes={limits.document_ttl_minutes} />

      <CvUploader
        busy={uploading}
        maxFileMb={limits.max_file_mb}
        maxFilesPerUpload={limits.max_files_per_upload}
        onFiles={(files) => void handleFiles(files)}
      />

      <div aria-live="polite">
        {lastAccepted > 0 && (
          <Alert tone="success" live={false} onDismiss={() => setLastAccepted(0)}>
            {plural(lastAccepted, "CV")} uploaded and text extracted. Review the preview below.
          </Alert>
        )}
      </div>
      {uploadError && <ErrorAlert error={uploadError} title="Upload failed" onDismiss={() => setUploadError(null)} />}
      {rejections.length > 0 && (
        <Alert
          tone="error"
          title={`${plural(rejections.length, "file")} could not be used`}
          onDismiss={() => setRejections([])}
        >
          <ul className="rejection-list">
            {rejections.map((r, i) => (
              <li key={`${r.filename}-${i}`}>
                <strong>{r.filename}</strong>: {r.message}
                <br />
                <span className="rejection-list__fix">What to do: {r.recovery}</span>
              </li>
            ))}
          </ul>
        </Alert>
      )}

      <div className="card">
        <div className="card__head">
          <h2 className="card__title">CVs ready for analysis</h2>
          <span className="hint">
            {state.documents.length} of {limits.max_documents_in_memory} max
          </span>
        </div>
        {state.documents.length === 0 ? (
          <p className="empty-state">No CVs yet. Upload files above, or load the synthetic demo in step 1.</p>
        ) : (
          <ul className="doc-list">
            {state.documents.map((candidate, index) => (
              <DocumentCard
                key={candidate.doc.document_id}
                candidate={candidate}
                position={index + 1}
                busy={!!replacing[candidate.doc.document_id]}
                error={replaceErrors[candidate.doc.document_id]}
                onLabelChange={(label) => dispatch({ type: "setDocLabel", id: candidate.doc.document_id, label })}
                onReplace={(file) => void handleReplace(candidate.doc.document_id, file)}
                onRemove={() => handleRemove(candidate.doc.document_id)}
                onDismissError={() => setReplaceErrors(({ [candidate.doc.document_id]: _, ...rest }) => rest)}
              />
            ))}
          </ul>
        )}
      </div>

      {showNextError && (
        <p className="form-summary" role="alert">
          <Icon name="error" size={16} /> Upload at least one CV before continuing.
        </p>
      )}
      <div className="page-actions">
        <button type="button" className="btn btn--secondary" onClick={onBack}>
          <Icon name="arrowLeft" size={16} /> Back to requirements
        </button>
        <button type="button" className="btn btn--primary" onClick={next} disabled={uploading}>
          Next: confirm and start <Icon name="arrowRight" size={16} />
        </button>
      </div>
    </section>
  );
}
