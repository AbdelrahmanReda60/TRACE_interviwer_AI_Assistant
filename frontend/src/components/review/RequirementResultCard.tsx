import type { RequirementPayload, RequirementResult } from "../../api/types";
import { STATUS_META } from "../../lib/status";
import { Icon } from "../common/Icon";
import { SourceTag } from "../common/SourceTag";
import { StatusBadge } from "../common/StatusBadge";

export function RequirementResultCard({
  item,
  requirement,
  isSelected,
  handoverId,
  onShowInCv,
  onAddQuestion,
  onHandover,
}: {
  item: RequirementResult;
  requirement?: RequirementPayload;
  isSelected: boolean;
  handoverId?: string;
  onShowInCv: () => void;
  onAddQuestion: () => void;
  onHandover: () => void;
}) {
  const isGemini = item.provider === "gemini";
  const headingId = `result-${item.requirement_id}`;

  return (
    <article
      className={`result-card result-card--${item.status}${isSelected ? " result-card--selected" : ""}`}
      aria-labelledby={headingId}
    >
      <header className="result-card__header">
        <div className="result-card__heading">
          <h4 id={headingId} className="result-card__title">
            {item.requirement_label}
          </h4>
          {requirement?.description && <p className="result-card__desc">{requirement.description}</p>}
        </div>
        <div className="result-card__badges">
          <StatusBadge status={item.status} />
          {isGemini ? (
            <SourceTag kind="ai">AI result · Gemini {item.model ? <code>{item.model}</code> : null}</SourceTag>
          ) : (
            <SourceTag kind="fallback">Fallback · not AI</SourceTag>
          )}
        </div>
      </header>

      <p className="result-card__status-meaning">{STATUS_META[item.status].description}</p>

      {/* 1. CV-sourced text (only when verified) */}
      {item.citation_check === "verified" && item.excerpt ? (
        <section className="block block--cv" aria-label="Quote from the CV">
          <div className="block__label">
            <SourceTag kind="cv">From the CV · {item.location?.label ?? "location unavailable"}</SourceTag>
            <span className="verify-chip verify-chip--ok">
              <Icon name="found" size={14} /> Quote verified word-for-word
            </span>
          </div>
          <blockquote className="cv-quote">{item.excerpt}</blockquote>
          <button type="button" className="link-button" onClick={onShowInCv}>
            <Icon name="eye" size={15} /> Show this in the CV text
          </button>
        </section>
      ) : (
        <p className={`no-quote${item.citation_check === "failed" ? " no-quote--failed" : ""}`}>
          <Icon name={item.citation_check === "failed" ? "warning" : "info"} size={15} /> {item.citation_note}
        </p>
      )}

      {/* 2. Explanation: Gemini OR a fixed TRACE fallback text — never mixed */}
      {item.explanation_source === "gemini" ? (
        <section className="block block--ai" aria-label="Explanation written by Gemini">
          <div className="block__label">
            <SourceTag kind="ai">Explanation written by Gemini</SourceTag>
            <span className="hint">AI-generated and may be wrong: check it against the CV</span>
          </div>
          <p>{item.explanation}</p>
        </section>
      ) : (
        <section className="block block--fallback" aria-label="TRACE fallback notice">
          <div className="block__label">
            <SourceTag kind="fallback">TRACE fallback notice · not AI-generated</SourceTag>
          </div>
          <p>{item.explanation}</p>
          {item.fallback_reason && (
            <p className="fallback-reason">
              <strong>Why a fallback was used: </strong>
              {item.fallback_reason.message}
            </p>
          )}
        </section>
      )}

      {/* 3. Optional neutral interview question */}
      {item.suggested_question && (
        <section className="block block--question" aria-label="Optional interview question">
          <div className="block__label">
            {item.question_source === "gemini" ? (
              <SourceTag kind="ai">Optional question suggested by Gemini</SourceTag>
            ) : (
              <SourceTag kind="fallback">Optional TRACE template question · not AI</SourceTag>
            )}
          </div>
          <p className="question-text">{item.suggested_question}</p>
          {item.question_note && <p className="hint">{item.question_note}</p>}
          <button type="button" className="btn btn--secondary btn--small" onClick={onAddQuestion}>
            <Icon name="plus" size={15} /> Add question to my notes
          </button>
        </section>
      )}

      <footer className="result-card__footer">
        {handoverId ? (
          <p className="handover-done">
            <Icon name="handover" size={16} /> Handed over to a human reviewer ({handoverId})
          </p>
        ) : (
          <button type="button" className="btn btn--ghost btn--small" onClick={onHandover}>
            <Icon name="handover" size={16} /> Hand over to a human reviewer
          </button>
        )}
      </footer>
    </article>
  );
}
