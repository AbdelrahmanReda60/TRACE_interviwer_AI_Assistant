import type { EvidenceStatus } from "../../api/types";
import { STATUS_META } from "../../lib/status";
import { Icon, type IconName } from "./Icon";

const ICONS: Record<EvidenceStatus, IconName> = {
  found: "found",
  unclear: "unclear",
  not_found: "notFound",
  needs_review: "needsReview",
};

/**
 * Status is always conveyed three ways: visible words, a distinct icon shape and a distinct
 * border style (solid / dashed / dotted / double) — never by colour alone.
 */
export function StatusBadge({ status, size = "md" }: { status: EvidenceStatus; size?: "sm" | "md" }) {
  const meta = STATUS_META[status];
  return (
    <span className={`status-badge status-badge--${status} status-badge--${size}`}>
      <Icon name={ICONS[status]} size={size === "sm" ? 15 : 18} />
      <span>{size === "sm" ? meta.short : meta.label}</span>
    </span>
  );
}
