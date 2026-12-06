import { useState } from "react";
import type { DocumentDetail } from "../../api/types";

const PREVIEW_CHARS = 1800;

/** Extracted text exactly as TRACE will analyse it, with page/line/paragraph labels. */
export function TextPreview({ doc }: { doc: DocumentDetail }) {
  const [showAll, setShowAll] = useState(false);
  let budget = PREVIEW_CHARS;
  const visible = showAll
    ? doc.segments
    : doc.segments.filter((s) => {
        if (budget <= 0) return false;
        budget -= s.text.length + 1;
        return true;
      });
  const hidden = doc.segments.length - visible.length;

  return (
    <div className="text-preview">
      <div className={`text-preview__body text-preview__body--${doc.segment_kind}`} tabIndex={0} aria-label="Extracted text preview">
        {visible.map((s) =>
          doc.segment_kind === "page" ? (
            <section key={s.index} className="text-preview__page">
              <p className="text-preview__page-label">{s.label}</p>
              <p className="text-preview__page-text">{s.text || <em>(no selectable text on this page)</em>}</p>
            </section>
          ) : (
            <div key={s.index} className="text-preview__row">
              <span className="text-preview__gutter" aria-hidden="true">
                {doc.segment_kind === "line" ? s.index : `¶${s.index}`}
              </span>
              <span className="text-preview__text">{s.text || " "}</span>
            </div>
          ),
        )}
      </div>
      {(hidden > 0 || showAll) && doc.segments.length > 1 && (
        <button type="button" className="link-button" onClick={() => setShowAll((v) => !v)}>
          {showAll ? "Show less" : `Show the full text (${hidden} more ${doc.segment_kind}${hidden === 1 ? "" : "s"})`}
        </button>
      )}
    </div>
  );
}
