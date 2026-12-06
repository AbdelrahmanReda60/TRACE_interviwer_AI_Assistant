import { useEffect, useRef, useState } from "react";
import { api, toErrorInfo, type ErrorInfo } from "../../api/client";
import type { HandoverPacket, RequirementResult } from "../../api/types";
import { STATUS_META } from "../../lib/status";
import { ErrorAlert, Spinner } from "../common/Alert";
import { Icon } from "../common/Icon";

export interface HandoverTarget {
  candidateLabel: string;
  item: RequirementResult;
}

/** Native <dialog>: focus is trapped inside while open and Esc closes it. */
export function HandoverDialog({
  target,
  onClose,
  onCreated,
}: {
  target: HandoverTarget | null;
  onClose: () => void;
  onCreated: (handoverId: string) => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ErrorInfo | null>(null);
  const [packet, setPacket] = useState<HandoverPacket | null>(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (target && !dialog.open) {
      setNote("");
      setError(null);
      setPacket(null);
      dialog.showModal();
    } else if (!target && dialog.open) {
      dialog.close();
    }
  }, [target]);

  const submit = async () => {
    if (!target) return;
    setBusy(true);
    setError(null);
    try {
      const { item } = target;
      const response = await api.handover({
        candidate_label: target.candidateLabel,
        requirement_label: item.requirement_label,
        status: item.status,
        provider: item.provider,
        fallback_reason_code: item.fallback_reason?.code ?? null,
        location_label: item.location?.label ?? "",
        interviewer_note: note,
      });
      setPacket(response.handover_packet);
      onCreated(response.handover_packet.handover_id);
    } catch (err) {
      setError(toErrorInfo(err));
    } finally {
      setBusy(false);
    }
  };

  const packetText = packet
    ? [
        `Handover ${packet.handover_id} (${packet.created_at})`,
        `Candidate: ${packet.candidate}`,
        `Requirement: ${packet.requirement}`,
        `TRACE status at handover: ${packet.trace_status_at_handover}`,
        `Result source: ${packet.result_source}`,
        `Cited location: ${packet.cited_location}`,
        `Interviewer note: ${packet.interviewer_note}`,
        "",
        packet.safeguard_message,
        ...packet.next_steps.map((s) => `- ${s}`),
      ].join("\n")
    : "";

  return (
    <dialog ref={ref} className="dialog" aria-labelledby="handover-title" onClose={onClose}>
      {target && (
        <div className="dialog__content">
          <div className="dialog__head">
            <h2 id="handover-title" className="dialog__title">
              <Icon name="handover" size={20} /> Hand over to a human reviewer
            </h2>
            <button type="button" className="icon-button" onClick={onClose} aria-label="Close dialog">
              <Icon name="close" size={18} />
            </button>
          </div>

          {!packet ? (
            <>
              <p>
                TRACE will stop making automated claims about <strong>{target.item.requirement_label}</strong> for{" "}
                <strong>{target.candidateLabel}</strong>. A person reviews it instead.
              </p>
              <dl className="dialog__facts">
                <div>
                  <dt>Current TRACE status</dt>
                  <dd>{STATUS_META[target.item.status].label}</dd>
                </div>
                <div>
                  <dt>Result source</dt>
                  <dd>{target.item.provider === "gemini" ? "Gemini (AI)" : "TRACE fallback (not AI)"}</dd>
                </div>
                <div>
                  <dt>Cited location</dt>
                  <dd>{target.item.location?.label ?? "None"}</dd>
                </div>
              </dl>
              <label htmlFor="handover-note" className="field-label">
                Note for the reviewer <span className="optional">(optional, written by you)</span>
              </label>
              <textarea
                id="handover-note"
                className="input input--textarea"
                rows={3}
                maxLength={4000}
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
              <p className="hint">
                The packet is created by the TRACE server and returned to you. It is not stored and is not sent to
                Gemini.
              </p>
              {error && <ErrorAlert error={error} />}
              <div className="dialog__actions">
                <button type="button" className="btn btn--secondary" onClick={onClose}>
                  Cancel
                </button>
                <button type="button" className="btn btn--primary" onClick={submit} disabled={busy}>
                  {busy ? <Spinner label="Creating…" /> : "Create handover packet"}
                </button>
              </div>
            </>
          ) : (
            <>
              <div className="alert alert--success" role="status">
                <Icon name="success" size={20} className="alert__icon" />
                <div className="alert__body">
                  <p className="alert__title">Handover {packet.handover_id} created</p>
                  <p>{packet.safeguard_message}</p>
                </div>
              </div>
              <h3 className="dialog__subtitle">Next steps for the human reviewer</h3>
              <ul className="dialog__list">
                {packet.next_steps.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
              <div className="dialog__actions">
                <button
                  type="button"
                  className="btn btn--secondary"
                  onClick={() => void navigator.clipboard?.writeText(packetText).catch(() => undefined)}
                >
                  <Icon name="copy" size={15} /> Copy packet
                </button>
                <button type="button" className="btn btn--primary" onClick={onClose}>
                  Done
                </button>
              </div>
            </>
          )}
        </div>
      )}
    </dialog>
  );
}
