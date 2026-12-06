// The browser talks ONLY to TRACE's own backend (same origin, /api/...).
// It never calls Gemini or any other external service, and it never sees the API key.

import type {
  CandidateReview,
  DemoResponse,
  HandoverPayload,
  HandoverResponse,
  HealthInfo,
  JobPayload,
  UploadResponse,
} from "./types";

export interface FieldError {
  field: string;
  message: string;
}

export class ApiError extends Error {
  readonly code: string;
  readonly recovery: string;
  readonly status: number;
  readonly fields: FieldError[];

  constructor(code: string, message: string, recovery: string, status: number, fields: FieldError[] = []) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.recovery = recovery;
    this.status = status;
    this.fields = fields;
  }
}

/** Plain, serialisable form of an error for storing in UI state. */
export interface ErrorInfo {
  code: string;
  message: string;
  recovery: string;
  fields?: FieldError[];
}

export function toErrorInfo(error: unknown): ErrorInfo {
  if (error instanceof ApiError) {
    return { code: error.code, message: error.message, recovery: error.recovery, fields: error.fields };
  }
  return {
    code: "unexpected",
    message: "Something went wrong in the browser.",
    recovery: "Reload the page and try again.",
  };
}

const BACKEND_HINT =
  "Make sure the backend is running (python -m uvicorn backend.main:app --port 8000), then try again.";

async function request<T>(path: string, init: RequestInit = {}, timeoutMs = 60_000): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  let response: Response;
  try {
    response = await fetch(path, { ...init, signal: controller.signal });
  } catch {
    window.clearTimeout(timer);
    if (controller.signal.aborted) {
      throw new ApiError(
        "client_timeout",
        "The TRACE server took too long to respond.",
        "Try again. If it keeps happening, check the backend console.",
        0,
      );
    }
    throw new ApiError("network_error", "TRACE can't reach its backend server.", BACKEND_HINT, 0);
  }
  window.clearTimeout(timer);

  let body: unknown = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }

  if (!response.ok) {
    const err = (body as { error?: Partial<ErrorInfo> } | null)?.error;
    throw new ApiError(
      err?.code ?? `http_${response.status}`,
      err?.message ?? "The TRACE server returned an unexpected response.",
      err?.recovery ?? BACKEND_HINT,
      response.status,
      err?.fields ?? [],
    );
  }
  if (body === null) {
    throw new ApiError("bad_response", "The TRACE server returned an unreadable response.", BACKEND_HINT, response.status);
  }
  return body as T;
}

const jsonPost = (payload: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(payload),
});

export const api = {
  health: () => request<HealthInfo>("/api/health", {}, 10_000),

  uploadDocuments(files: File[]) {
    const form = new FormData();
    for (const file of files) form.append("files", file, file.name);
    return request<UploadResponse>("/api/documents", { method: "POST", body: form }, 120_000);
  },

  deleteDocument: (documentId: string) =>
    request<{ deleted: boolean }>(`/api/documents/${encodeURIComponent(documentId)}`, { method: "DELETE" }, 15_000),

  /** The only call that can lead to Gemini — and it goes to our backend, which decides. */
  analyze: (job: JobPayload, documentId: string) =>
    request<CandidateReview>("/api/analyze", jsonPost({ job, document_id: documentId }), 180_000),

  loadDemo: () => request<DemoResponse>("/api/demo/load", { method: "POST" }, 15_000),

  handover: (payload: HandoverPayload) => request<HandoverResponse>("/api/handover", jsonPost(payload), 15_000),
};
