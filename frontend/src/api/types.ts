// Types mirroring the backend schemas in backend/models.py.

export type EvidenceStatus = "found" | "unclear" | "not_found" | "needs_review";
export type Provider = "gemini" | "fallback";
export type CitationCheck = "verified" | "failed" | "not_applicable";
export type SegmentKind = "page" | "line" | "paragraph";
export type FileType = "pdf" | "txt" | "docx";

export interface RequirementPayload {
  id: string;
  label: string;
  description: string;
}

export interface JobPayload {
  title: string;
  requirements: RequirementPayload[];
}

export interface DocumentSegment {
  kind: SegmentKind;
  index: number;
  label: string;
  text: string;
  heading: string | null;
}

export interface DocumentDetail {
  document_id: string;
  filename: string;
  file_type: FileType;
  size_bytes: number;
  char_count: number;
  segment_kind: SegmentKind;
  segment_count: number;
  extraction_method: string;
  location_support: string;
  warnings: string[];
  is_demo: boolean;
  expires_in_seconds: number;
  segments: DocumentSegment[];
}

export interface UploadRejection {
  filename: string;
  code: string;
  message: string;
  recovery: string;
}

export interface UploadResponse {
  accepted: DocumentDetail[];
  rejected: UploadRejection[];
}

export interface SourceLocation {
  kind: SegmentKind;
  label: string;
  start: number;
  end: number;
  heading: string | null;
  char_start: number;
  char_end: number;
}

export interface FallbackReason {
  code: string;
  message: string;
}

export interface RequirementResult {
  requirement_id: string;
  requirement_label: string;
  status: EvidenceStatus;
  excerpt: string;
  location: SourceLocation | null;
  explanation: string;
  explanation_source: "gemini" | "trace_fallback";
  suggested_question: string;
  question_source: "gemini" | "trace_template" | "none";
  question_note: string;
  provider: Provider;
  model: string | null;
  fallback_reason: FallbackReason | null;
  citation_verified: boolean;
  citation_check: CitationCheck;
  citation_note: string;
}

export interface CoverageSummary {
  total_requirements: number;
  found: number;
  unclear: number;
  not_found: number;
  needs_review: number;
  percent: number;
  formula: string;
  scope_note: string;
}

export interface ReviewProvenance {
  provider_summary: "gemini" | "fallback" | "mixed";
  gemini_configured: boolean;
  gemini_called: boolean;
  gemini_succeeded: boolean;
  model: string | null;
  fallback_reason: FallbackReason | null;
  items_from_gemini: number;
  items_from_fallback: number;
  quotes_verified: number;
  quotes_rejected: number;
  route: string;
  gemini_function: string;
  extraction_method: string;
  prompt_version: string;
}

export interface CandidateReview {
  review_id: string;
  document_id: string;
  filename: string;
  is_demo: boolean;
  job_title: string;
  generated_at: string;
  items: RequirementResult[];
  coverage: CoverageSummary;
  provenance: ReviewProvenance;
}

export interface HealthInfo {
  status: string;
  version: string;
  ai: {
    provider_mode: string;
    gemini_configured: boolean;
    model: string;
    timeout_seconds: number;
    called_from: string;
  };
  limits: {
    allowed_extensions: string[];
    max_file_mb: number;
    max_files_per_upload: number;
    max_documents_in_memory: number;
    max_pdf_pages: number;
    max_extracted_chars: number;
    max_requirements: number;
    document_ttl_minutes: number;
  };
  privacy: {
    files_written_to_disk: boolean;
    retention: string;
    cv_text_sent_to: string;
  };
  demo_available: boolean;
}

export interface DemoResponse {
  notice: string;
  job: JobPayload;
  documents: DocumentDetail[];
}

export interface HandoverPayload {
  candidate_label: string;
  requirement_label: string;
  status: EvidenceStatus | null;
  provider: Provider | null;
  fallback_reason_code: string | null;
  location_label: string;
  interviewer_note: string;
}

export interface HandoverPacket {
  handover_id: string;
  created_at: string;
  candidate: string;
  requirement: string;
  trace_status_at_handover: string;
  result_source: string;
  fallback_reason_code: string | null;
  cited_location: string;
  interviewer_note: string;
  status: string;
  safeguard_message: string;
  next_steps: string[];
  stored_on_server: boolean;
}

export interface HandoverResponse {
  success: boolean;
  message: string;
  handover_packet: HandoverPacket;
}
