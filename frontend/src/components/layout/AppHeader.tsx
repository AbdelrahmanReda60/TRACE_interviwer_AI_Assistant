import type { HealthInfo } from "../../api/types";
import { Icon } from "../common/Icon";

export type BackendState = { kind: "checking" } | { kind: "ok"; health: HealthInfo } | { kind: "down" };

function AiStatus({ backend, onRetry }: { backend: BackendState; onRetry: () => void }) {
  if (backend.kind === "checking") {
    return <span className="ai-status ai-status--checking">Checking the TRACE server…</span>;
  }
  if (backend.kind === "down") {
    return (
      <span className="ai-status ai-status--down">
        <Icon name="error" size={16} />
        <span>Backend not reachable</span>
        <button type="button" className="link-button" onClick={onRetry}>
          Retry
        </button>
      </span>
    );
  }
  const { ai } = backend.health;
  if (ai.gemini_configured) {
    return (
      <span className="ai-status ai-status--on" title="Gemini is called only by the TRACE server (POST /api/analyze).">
        <Icon name="sparkle" size={16} />
        <span>
          AI on: Gemini <code>{ai.model}</code> (called by the server)
        </span>
      </span>
    );
  }
  return (
    <span className="ai-status ai-status--off">
      <Icon name="rule" size={16} />
      <span>{ai.provider_mode === "gemini" ? "AI off: Gemini not configured" : "AI off: fallback mode"}</span>
    </span>
  );
}

export function AppHeader({ backend, onRetry }: { backend: BackendState; onRetry: () => void }) {
  return (
    <header className="app-header">
      <div className="app-header__inner">
        <div className="brand">
          <span className="brand__mark" aria-hidden="true">
            T
          </span>
          <div>
            <p className="brand__name">TRACE</p>
            <p className="brand__tagline">Evidence review workbench for interviewers</p>
          </div>
        </div>
        <div className="app-header__meta">
          <span className="tag tag--prototype">Course prototype · fictional data only</span>
          <AiStatus backend={backend} onRetry={onRetry} />
        </div>
      </div>
    </header>
  );
}
