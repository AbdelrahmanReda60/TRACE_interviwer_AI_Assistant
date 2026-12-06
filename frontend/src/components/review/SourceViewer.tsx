import { useEffect, useMemo, useRef } from "react";
import type { DocumentDetail, SourceLocation } from "../../api/types";
import { highlightSegments } from "../../lib/highlight";
import { SourceTag } from "../common/SourceTag";

/** The CV text exactly as TRACE extracted it (and as Gemini received it), with the selected quote highlighted. */
export function SourceViewer({ doc, location, label }: { doc: DocumentDetail; location: SourceLocation | null; label: string }) {
  const bodyRef = useRef<HTMLDivElement>(null);
  const parts = useMemo(
    () => highlightSegments(doc.segments, location ? { start: location.char_start, end: location.char_end } : null),
    [doc.segments, location],
  );

  useEffect(() => {
    if (!location || !bodyRef.current) return;
    const mark = bodyRef.current.querySelector("mark");
    if (mark) {
      const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      mark.scrollIntoView({ block: "center", behavior: reduce ? "auto" : "smooth" });
    }
  }, [location, doc.document_id]);

  return (
    <section className="side-panel source-viewer" aria-labelledby="source-viewer-title">
      <div className="side-panel__head">
        <h3 id="source-viewer-title" className="side-panel__title">
          CV text as extracted
        </h3>
        <SourceTag kind="cv" />
      </div>
      <p className="hint">
        {label} · <code>{doc.filename}</code>. This is the exact text the analysis used.{" "}
        {location ? `Highlighted: ${location.label}.` : 'Choose "Show this in the CV text" on a result to highlight its quote.'}
      </p>
      <div
        ref={bodyRef}
        className={`source-viewer__body source-viewer__body--${doc.segment_kind}`}
        tabIndex={0}
        aria-label={`Extracted text of ${label}`}
      >
        {doc.segments.map((segment, i) => {
          const content = parts[i].map((part, j) =>
            part.highlighted ? <mark key={j}>{part.text}</mark> : <span key={j}>{part.text}</span>,
          );
          if (doc.segment_kind === "page") {
            return (
              <section key={segment.index} className="source-viewer__page">
                <p className="source-viewer__page-label">{segment.label}</p>
                <p className="source-viewer__page-text">{segment.text ? content : <em>(no selectable text)</em>}</p>
              </section>
            );
          }
          return (
            <div key={segment.index} className="source-viewer__row">
              <span className="source-viewer__gutter" aria-hidden="true">
                {doc.segment_kind === "line" ? segment.index : `¶${segment.index}`}
              </span>
              <span className="source-viewer__text">{segment.text ? content : " "}</span>
            </div>
          );
        })}
      </div>
    </section>
  );
}
