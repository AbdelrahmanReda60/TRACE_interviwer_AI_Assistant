import type { ReactNode } from "react";
import type { ErrorInfo } from "../../api/client";
import { Icon, type IconName } from "./Icon";

type Tone = "info" | "warning" | "error" | "success";

const ICON: Record<Tone, IconName> = { info: "info", warning: "warning", error: "error", success: "success" };

export function Alert({
  tone,
  title,
  children,
  onDismiss,
  live = tone === "error",
}: {
  tone: Tone;
  title?: ReactNode;
  children?: ReactNode;
  onDismiss?: () => void;
  live?: boolean;
}) {
  return (
    <div className={`alert alert--${tone}`} role={live ? "alert" : undefined}>
      <Icon name={ICON[tone]} size={20} className="alert__icon" />
      <div className="alert__body">
        {title && <p className="alert__title">{title}</p>}
        {children}
      </div>
      {onDismiss && (
        <button type="button" className="icon-button" onClick={onDismiss} aria-label="Dismiss message">
          <Icon name="close" size={16} />
        </button>
      )}
    </div>
  );
}

/** Standard rendering of a backend/browser error: what happened + what to do next. */
export function ErrorAlert({ error, title, onDismiss, action }: {
  error: ErrorInfo;
  title?: string;
  onDismiss?: () => void;
  action?: ReactNode;
}) {
  return (
    <Alert tone="error" title={title ?? error.message} onDismiss={onDismiss}>
      {title && <p>{error.message}</p>}
      {error.recovery && (
        <p>
          <strong>What to do: </strong>
          {error.recovery}
        </p>
      )}
      {error.fields && error.fields.length > 0 && (
        <ul className="alert__list">
          {error.fields.map((f, i) => (
            <li key={i}>
              {f.field ? <code>{f.field}</code> : null} {f.message}
            </li>
          ))}
        </ul>
      )}
      {action && <div className="alert__actions">{action}</div>}
    </Alert>
  );
}

export function Spinner({ label }: { label: string }) {
  return (
    <span className="spinner-wrap" role="status">
      <span className="spinner" aria-hidden="true" />
      <span>{label}</span>
    </span>
  );
}
