import type { CoverageSummary, EvidenceStatus } from "../../api/types";
import { coverageFormulaText, formatPercent, plural } from "../../lib/format";
import { STATUS_META, STATUS_ORDER } from "../../lib/status";
import { StatusBadge } from "../common/StatusBadge";

const COUNT_KEY: Record<EvidenceStatus, keyof CoverageSummary> = {
  found: "found",
  unclear: "unclear",
  not_found: "not_found",
  needs_review: "needs_review",
};

export function EvidenceCoverageCard({ coverage }: { coverage: CoverageSummary }) {
  const { found, total_requirements: total, needs_review: needsReview } = coverage;
  return (
    <section className="coverage-card" aria-labelledby="coverage-title">
      <div className="coverage-card__head">
        <h3 id="coverage-title" className="coverage-card__title">
          Evidence Coverage <span className="coverage-card__scope">(documentation in this CV only)</span>
        </h3>
      </div>
      <div className="coverage-card__main">
        <p className="coverage-card__value">{formatPercent(coverage.percent)}</p>
        <div className="coverage-card__summary">
          <p>
            <strong>
              {found} of {plural(total, "requirement")}
            </strong>{" "}
            {found === 1 ? "has" : "have"} a clear, verified quote in this CV.
          </p>
          <div className="coverage-bar" aria-hidden="true">
            <span className="coverage-bar__fill" style={{ width: `${Math.min(100, coverage.percent)}%` }} />
          </div>
        </div>
      </div>

      <ul className="coverage-card__counts" aria-label="Breakdown by status">
        {STATUS_ORDER.map((status) => (
          <li key={status}>
            <StatusBadge status={status} size="sm" />
            <span className="coverage-card__count">
              {coverage[COUNT_KEY[status]] as number}
              <span className="visually-hidden"> {STATUS_META[status].label}</span>
            </span>
          </li>
        ))}
      </ul>

      <dl className="coverage-card__explain">
        <div>
          <dt>How it is calculated</dt>
          <dd>
            <code>{coverageFormulaText(coverage)}</code>. Only "Found in CV" counts. "Unclear", "No evidence" and "Needs
            human review" all count as not covered.
          </dd>
        </div>
        <div>
          <dt>What it does not mean</dt>
          <dd>
            This describes evidence written in this CV only. It is <strong>not</strong> a measure of the candidate's
            suitability, <strong>not</strong> a ranking and <strong>not</strong> a hiring recommendation. Candidates
            are never compared or sorted by this number.
          </dd>
        </div>
      </dl>
      {needsReview > 0 && (
        <p className="coverage-card__note">
          {plural(needsReview, "requirement")} could not be checked automatically. Review{" "}
          {needsReview === 1 ? "it" : "them"} yourself before relying on this number.
        </p>
      )}
    </section>
  );
}
