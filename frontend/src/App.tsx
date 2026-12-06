import { useCallback, useEffect, useReducer, useRef, useState, type ReactNode } from "react";
import { api, toErrorInfo, type ErrorInfo } from "./api/client";
import type { HealthInfo, JobPayload } from "./api/types";
import { Alert, ErrorAlert } from "./components/common/Alert";
import { AppHeader, type BackendState } from "./components/layout/AppHeader";
import { TransparencyBanner } from "./components/layout/Notices";
import { StepNav } from "./components/layout/StepNav";
import { toJobPayload, validateJob } from "./lib/requirements";
import { CandidateCvsPage } from "./pages/CandidateCvsPage";
import { ConfirmPage } from "./pages/ConfirmPage";
import { JobRequirementsPage } from "./pages/JobRequirementsPage";
import { ReviewPage } from "./pages/ReviewPage";
import { initialState, reducer, STEPS, type Step } from "./state/workflow";

// Used until /api/health answers; the server enforces its own limits regardless.
const DEFAULT_LIMITS: HealthInfo["limits"] = {
  allowed_extensions: [".docx", ".pdf", ".txt"],
  max_file_mb: 5,
  max_files_per_upload: 10,
  max_documents_in_memory: 20,
  max_pdf_pages: 30,
  max_extracted_chars: 60000,
  max_requirements: 12,
  document_ttl_minutes: 60,
};

const ANALYSIS_CONCURRENCY = 2;

export function App() {
  const [state, dispatch] = useReducer(reducer, initialState);
  const [backend, setBackend] = useState<BackendState>({ kind: "checking" });
  const [demoBusy, setDemoBusy] = useState(false);
  const [demoError, setDemoError] = useState<ErrorInfo | null>(null);
  const [announcement, setAnnouncement] = useState("");
  const headingRef = useRef<HTMLHeadingElement>(null);
  const firstRender = useRef(true);
  const runId = useRef(0);

  const health = backend.kind === "ok" ? backend.health : null;
  const limits = health?.limits ?? DEFAULT_LIMITS;

  const checkBackend = useCallback(async () => {
    setBackend({ kind: "checking" });
    try {
      setBackend({ kind: "ok", health: await api.health() });
    } catch {
      setBackend({ kind: "down" });
    }
  }, []);

  useEffect(() => {
    void checkBackend();
  }, [checkBackend]);

  // Move focus to the new step's heading and announce it (not on first load).
  useEffect(() => {
    if (firstRender.current) {
      firstRender.current = false;
      return;
    }
    headingRef.current?.focus();
    const index = STEPS.findIndex((s) => s.id === state.step);
    setAnnouncement(`Step ${index + 1} of ${STEPS.length}: ${STEPS[index].title}`);
  }, [state.step]);

  // Warn before closing the tab while there is in-memory work (CVs, notes).
  useEffect(() => {
    const hasWork = state.documents.length > 0 || Object.values(state.notes).some((n) => n.trim());
    if (!hasWork) return;
    const handler = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [state.documents.length, state.notes]);

  const jobValid = validateJob(state.jobTitle, state.requirements, limits.max_requirements).valid;
  const canVisit = (step: Step) => {
    if (step === "job" || step === "cvs") return true;
    if (step === "confirm") return jobValid && state.documents.length > 0;
    return state.analyzedJob !== null;
  };
  const goTo = (step: Step) => dispatch({ type: "setStep", step });

  const analyzeOne = async (job: JobPayload, documentId: string, run: number) => {
    if (run !== runId.current) return;
    dispatch({ type: "analysisUpdate", docId: documentId, entry: { state: "running" } });
    try {
      const review = await api.analyze(job, documentId);
      if (run === runId.current) dispatch({ type: "analysisUpdate", docId: documentId, entry: { state: "done", review } });
    } catch (err) {
      if (run === runId.current) {
        dispatch({ type: "analysisUpdate", docId: documentId, entry: { state: "error", error: toErrorInfo(err) } });
      }
    }
  };

  const startAnalysis = async () => {
    const job = toJobPayload(state.jobTitle, state.requirements);
    const docIds = state.documents.map((d) => d.doc.document_id);
    const run = ++runId.current;
    dispatch({ type: "startAnalysis", job, docIds });
    const queue = [...docIds];
    const worker = async () => {
      while (queue.length) await analyzeOne(job, queue.shift() as string, run);
    };
    await Promise.all(Array.from({ length: Math.min(ANALYSIS_CONCURRENCY, queue.length) }, worker));
  };

  const retryOne = (documentId: string) => {
    if (!state.analyzedJob) return;
    dispatch({ type: "queueAnalysis", docId: documentId });
    void analyzeOne(state.analyzedJob, documentId, runId.current);
  };

  const deleteAllOnServer = () => {
    for (const { doc } of state.documents) void api.deleteDocument(doc.document_id).catch(() => undefined);
  };

  const loadDemo = async () => {
    const hasSetup = state.documents.length > 0 || state.requirements.some((r) => r.label.trim()) || state.jobTitle.trim();
    if (hasSetup && !window.confirm("Load the synthetic demo? This replaces your current job, requirements, CVs and notes.")) {
      return;
    }
    setDemoBusy(true);
    setDemoError(null);
    try {
      const demo = await api.loadDemo();
      deleteAllOnServer();
      runId.current += 1;
      dispatch({ type: "loadDemo", job: demo.job, docs: demo.documents, notice: demo.notice });
    } catch (err) {
      setDemoError(toErrorInfo(err));
    } finally {
      setDemoBusy(false);
    }
  };

  const startOver = () => {
    if (!window.confirm("Start over? This removes all CVs from the TRACE server and clears your results and notes.")) return;
    deleteAllOnServer();
    runId.current += 1;
    dispatch({ type: "reset" });
  };

  let page: ReactNode;
  switch (state.step) {
    case "job":
      page = (
        <JobRequirementsPage
          state={state}
          dispatch={dispatch}
          headingRef={headingRef}
          maxRequirements={limits.max_requirements}
          demoAvailable={health?.demo_available ?? false}
          demoBusy={demoBusy}
          demoError={demoError}
          onLoadDemo={() => void loadDemo()}
          onDismissDemoError={() => setDemoError(null)}
          onNext={() => goTo("cvs")}
        />
      );
      break;
    case "cvs":
      page = (
        <CandidateCvsPage
          state={state}
          dispatch={dispatch}
          headingRef={headingRef}
          limits={limits}
          modelLabel={health?.ai.gemini_configured ? health.ai.model : undefined}
          onBack={() => goTo("job")}
          onNext={() => goTo(jobValid ? "confirm" : "job")}
        />
      );
      break;
    case "confirm":
      page = (
        <ConfirmPage
          state={state}
          dispatch={dispatch}
          headingRef={headingRef}
          ai={health?.ai ?? null}
          onEdit={goTo}
          onStart={() => void startAnalysis()}
        />
      );
      break;
    case "review":
      page = (
        <ReviewPage
          state={state}
          dispatch={dispatch}
          headingRef={headingRef}
          onRetry={retryOne}
          onRerunAll={() => goTo("confirm")}
          onEditSetup={() => goTo("job")}
        />
      );
      break;
  }

  return (
    <>
      <a href="#main" className="skip-link">
        Skip to main content
      </a>
      <AppHeader backend={backend} onRetry={() => void checkBackend()} />
      <div className="app-shell">
        <TransparencyBanner />
        {backend.kind === "down" && (
          <ErrorAlert
            error={{
              code: "network_error",
              message: "TRACE can't reach its backend server.",
              recovery:
                "Start it from the project folder with: python -m uvicorn backend.main:app --port 8000. Then press Retry.",
            }}
            action={
              <button type="button" className="btn btn--secondary btn--small" onClick={() => void checkBackend()}>
                Retry
              </button>
            }
          />
        )}
        {state.demoNotice && (
          <Alert tone="info" title="Synthetic demo mode">
            <p>{state.demoNotice}</p>
          </Alert>
        )}
        <StepNav current={state.step} canVisit={canVisit} onSelect={goTo} />
        <main id="main" tabIndex={-1} className="app-main">
          {page}
        </main>
        <footer className="app-footer">
          <p>
            TRACE {health?.version ?? ""} · Course prototype for human-AI interaction. Gemini is called only by the
            TRACE server (<code>POST /api/analyze</code>). No ranking, scoring or hiring recommendations.
          </p>
          <button type="button" className="link-button" onClick={startOver}>
            Start over and clear everything
          </button>
        </footer>
      </div>
      <p className="visually-hidden" aria-live="polite">
        {announcement}
      </p>
    </>
  );
}
