import type { ReactNode } from "react";
import { Icon, type IconName } from "./Icon";

/**
 * Who wrote this text? One consistent visual language across the app:
 *  cv       — copied from the uploaded CV (verified)
 *  ai       — written by Gemini (AI-generated)
 *  fallback — written by a fixed TRACE rule (not AI)
 *  human    — written by you
 */
export type SourceKind = "cv" | "ai" | "fallback" | "human";

const META: Record<SourceKind, { icon: IconName; text: string }> = {
  cv: { icon: "document", text: "From the CV" },
  ai: { icon: "sparkle", text: "AI · Gemini" },
  fallback: { icon: "rule", text: "TRACE fallback · not AI" },
  human: { icon: "pen", text: "Written by you" },
};

export function SourceTag({ kind, children }: { kind: SourceKind; children?: ReactNode }) {
  const meta = META[kind];
  return (
    <span className={`source-tag source-tag--${kind}`}>
      <Icon name={meta.icon} size={14} />
      <span>{children ?? meta.text}</span>
    </span>
  );
}
