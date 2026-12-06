import { useState } from "react";
import { Icon } from "../common/Icon";
import { SourceTag } from "../common/SourceTag";

/** Human-entered notes. Kept only in this browser tab: not sent to Gemini or stored on the server. */
export function NotesPanel({ label, value, onChange }: { label: string; value: string; onChange: (text: string) => void }) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  const download = () => {
    const blob = new Blob([`TRACE interviewer notes: ${label}\n\n${value}\n`], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `trace-notes-${label.replace(/[^a-z0-9]+/gi, "-").toLowerCase() || "candidate"}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <section className="side-panel notes-panel" aria-labelledby="notes-title">
      <div className="side-panel__head">
        <h3 id="notes-title" className="side-panel__title">
          Your notes
        </h3>
        <SourceTag kind="human" />
      </div>
      <label htmlFor="notes-input" className="hint">
        Notes for {label}. They stay in this browser tab only: they are not sent to Gemini or saved on the server, and
        closing the tab clears them.
      </label>
      <textarea
        id="notes-input"
        className="input input--textarea notes-panel__input"
        rows={8}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Your observations, follow-up questions, and anything you checked in the CV yourself…"
      />
      <div className="notes-panel__actions">
        <button type="button" className="btn btn--secondary btn--small" onClick={copy} disabled={!value.trim()}>
          <Icon name="copy" size={15} /> {copied ? "Copied" : "Copy notes"}
        </button>
        <button type="button" className="btn btn--secondary btn--small" onClick={download} disabled={!value.trim()}>
          <Icon name="download" size={15} /> Download .txt
        </button>
      </div>
      <p className="visually-hidden" aria-live="polite">
        {copied ? "Notes copied to the clipboard." : ""}
      </p>
    </section>
  );
}
