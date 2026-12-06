import type { ReactNode } from "react";
import type { CandidateReview } from "../../api/types";
import { formatTime, plural } from "../../lib/format";
import { Icon, type IconName } from "../common/Icon";

function Step({ icon, title, children, tone = "done" }: {
  icon: IconName;
  title: string;
  children: ReactNode;
  tone?: "done" | "skipped" | "warn";
}) {
  return (
    <li className={`how-step how-step--${tone}`}>
      <span className="how-step__icon">
        <Icon name={icon} size={18} />
      </span>
      <div>
        <p className="how-step__title">{title}</p>
        <div className="how-step__text">{children}</div>
      </div>
    </li>
  );
}

/** A plain-language trace of exactly how this CV's results were produced. */
export function HowProducedPanel({ review, requirementCount }: { review: CandidateReview; requirementCount: number }) {
  const p = review.provenance;
  const total = review.items.length;

  let aiStep: ReactNode;
  if (p.gemini_called && p.gemini_succeeded) {
    aiStep = (
      <Step icon="sparkle" title={`Sent to Gemini (${p.model})`}>
        <p>
          The TRACE server sent your {plural(requirementCount, "requirement")} and this CV's extracted text to Google
          Gemini in one request: <code>{p.route}</code> → <code>{p.gemini_function}</code>. Your browser did not contact
          Gemini.
        </p>
      </Step>
    );
  } else if (p.gemini_called) {
    aiStep = (
      <Step icon="warning" title="Gemini was called, but no usable answer came back" tone="warn">
        <p>{p.fallback_reason?.message}</p>
      </Step>
    );
  } else {
    aiStep = (
      <Step icon="rule" title="Gemini was not called" tone="skipped">
        <p>{p.fallback_reason?.message}</p>
      </Step>
    );
  }

  return (
    <details className="how-panel" open>
      <summary>
        <span className="how-panel__summary-title">How this review was produced</span>
        <span className={`provider-pill provider-pill--${p.provider_summary}`}>
          {p.provider_summary === "gemini"
            ? "Result source: Gemini"
            : p.provider_summary === "fallback"
              ? "Result source: fallback (no AI)"
              : "Result source: Gemini + fallback"}
        </span>
      </summary>
      <ol className="how-steps">
        <Step icon="server" title="Text extracted on the TRACE server">
          <p>
            <code>{review.filename}</code> was read with {p.extraction_method}. The file was not saved to disk.
          </p>
        </Step>
        {aiStep}
        <Step icon="shield" title="Quotes checked by TRACE" tone={p.quotes_rejected > 0 ? "warn" : p.gemini_succeeded ? "done" : "skipped"}>
          <p>
            {p.gemini_succeeded
              ? `TRACE searched for every quote word-for-word in the extracted text: ${p.quotes_verified} verified, ${p.quotes_rejected} rejected. Rejected quotes are hidden. Page, line or paragraph locations come from TRACE's own match, not from the AI.`
              : "No AI quotes to check."}
          </p>
        </Step>
        <Step icon={p.items_from_fallback > 0 ? "needsReview" : "found"} title="Results" tone={p.items_from_fallback > 0 ? "warn" : "done"}>
          <p>
            {p.items_from_gemini} of {total} results come from Gemini.{" "}
            {p.items_from_fallback > 0
              ? `${p.items_from_fallback} ${p.items_from_fallback === 1 ? "is a TRACE fallback" : "are TRACE fallbacks"} marked "Needs human review". Fallbacks are not AI output and make no claim about the candidate.`
              : "No fallbacks were needed."}
          </p>
        </Step>
        <Step icon="pen" title="You decide">
          <p>TRACE does not rank, score or recommend candidates. Interpreting the evidence is up to you.</p>
        </Step>
      </ol>
      <p className="how-panel__meta">
        Review {review.review_id} · {formatTime(review.generated_at)} · prompt {p.prompt_version}
      </p>
    </details>
  );
}
