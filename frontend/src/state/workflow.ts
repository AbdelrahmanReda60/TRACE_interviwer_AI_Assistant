// Single source of truth for the interviewer workflow (kept in memory only — nothing is
// written to localStorage, so closing the tab clears CV previews, results and notes).

import type { ErrorInfo } from "../api/client";
import type { CandidateReview, DocumentDetail, JobPayload } from "../api/types";
import { defaultCandidateLabel, newRequirementId, type DraftRequirement } from "../lib/requirements";

export type Step = "job" | "cvs" | "confirm" | "review";
export const STEPS: { id: Step; title: string }[] = [
  { id: "job", title: "Job requirements" },
  { id: "cvs", title: "Candidate CVs" },
  { id: "confirm", title: "Confirm & start" },
  { id: "review", title: "Review evidence" },
];

export interface CandidateDoc {
  doc: DocumentDetail;
  label: string;
}

export type AnalysisEntry =
  | { state: "queued" }
  | { state: "running" }
  | { state: "done"; review: CandidateReview }
  | { state: "error"; error: ErrorInfo };

export interface HandoverRecord {
  handoverId: string;
}

export interface WorkflowState {
  step: Step;
  jobTitle: string;
  requirements: DraftRequirement[];
  documents: CandidateDoc[];
  analyses: Record<string, AnalysisEntry>;
  analyzedJob: JobPayload | null;
  selectedDocId: string | null;
  notes: Record<string, string>;
  handovers: Record<string, HandoverRecord>; // key: `${docId}::${requirementId}`
  confirmations: { requirements: boolean; synthetic: boolean };
  demoNotice: string | null;
}

export const initialState: WorkflowState = {
  step: "job",
  jobTitle: "",
  requirements: [{ id: newRequirementId(), label: "", description: "" }],
  documents: [],
  analyses: {},
  analyzedJob: null,
  selectedDocId: null,
  notes: {},
  handovers: {},
  confirmations: { requirements: false, synthetic: false },
  demoNotice: null,
};

export type Action =
  | { type: "setStep"; step: Step }
  | { type: "setJobTitle"; title: string }
  | { type: "addRequirement" }
  | { type: "addRequirements"; items: { label: string; description: string }[] }
  | { type: "updateRequirement"; id: string; patch: Partial<Omit<DraftRequirement, "id">> }
  | { type: "removeRequirement"; id: string }
  | { type: "moveRequirement"; id: string; direction: -1 | 1 }
  | { type: "addDocuments"; docs: DocumentDetail[] }
  | { type: "replaceDocument"; oldId: string; doc: DocumentDetail }
  | { type: "removeDocument"; id: string }
  | { type: "setDocLabel"; id: string; label: string }
  | { type: "setConfirmation"; key: "requirements" | "synthetic"; value: boolean }
  | { type: "startAnalysis"; job: JobPayload; docIds: string[] }
  | { type: "analysisUpdate"; docId: string; entry: AnalysisEntry }
  | { type: "queueAnalysis"; docId: string }
  | { type: "selectDoc"; id: string }
  | { type: "setNote"; docId: string; text: string }
  | { type: "appendNote"; docId: string; text: string }
  | { type: "recordHandover"; key: string; handoverId: string }
  | { type: "loadDemo"; job: JobPayload; docs: DocumentDetail[]; notice: string }
  | { type: "reset" };

function withoutKey<T>(record: Record<string, T>, key: string): Record<string, T> {
  const copy = { ...record };
  delete copy[key];
  return copy;
}

/** Editing the setup after an analysis means the confirmations must be given again. */
const unconfirmed = { requirements: false, synthetic: false };

export function reducer(state: WorkflowState, action: Action): WorkflowState {
  switch (action.type) {
    case "setStep":
      return { ...state, step: action.step };

    case "setJobTitle":
      return { ...state, jobTitle: action.title, confirmations: unconfirmed };

    case "addRequirement":
      return {
        ...state,
        confirmations: unconfirmed,
        requirements: [
          ...state.requirements,
          { id: newRequirementId(state.requirements.map((r) => r.id)), label: "", description: "" },
        ],
      };

    case "addRequirements": {
      // Replace a single untouched empty row instead of keeping it.
      const base = state.requirements.filter((r) => r.label.trim() || r.description.trim());
      const ids = base.map((r) => r.id);
      const added = action.items.map((item) => {
        const id = newRequirementId(ids);
        ids.push(id);
        return { id, ...item };
      });
      return { ...state, confirmations: unconfirmed, requirements: [...base, ...added] };
    }

    case "updateRequirement":
      return {
        ...state,
        confirmations: unconfirmed,
        requirements: state.requirements.map((r) => (r.id === action.id ? { ...r, ...action.patch } : r)),
      };

    case "removeRequirement":
      return {
        ...state,
        confirmations: unconfirmed,
        requirements: state.requirements.filter((r) => r.id !== action.id),
      };

    case "moveRequirement": {
      const index = state.requirements.findIndex((r) => r.id === action.id);
      const target = index + action.direction;
      if (index < 0 || target < 0 || target >= state.requirements.length) return state;
      const next = [...state.requirements];
      [next[index], next[target]] = [next[target], next[index]];
      return { ...state, requirements: next };
    }

    case "addDocuments":
      return {
        ...state,
        confirmations: unconfirmed,
        documents: [
          ...state.documents,
          ...action.docs.map((doc) => ({ doc, label: defaultCandidateLabel(doc.filename) })),
        ],
      };

    case "replaceDocument":
      return {
        ...state,
        confirmations: unconfirmed,
        analyses: withoutKey(state.analyses, action.oldId),
        notes: withoutKey(state.notes, action.oldId),
        selectedDocId: state.selectedDocId === action.oldId ? action.doc.document_id : state.selectedDocId,
        documents: state.documents.map((d) =>
          d.doc.document_id === action.oldId ? { doc: action.doc, label: d.label } : d,
        ),
      };

    case "removeDocument": {
      const documents = state.documents.filter((d) => d.doc.document_id !== action.id);
      return {
        ...state,
        confirmations: unconfirmed,
        documents,
        analyses: withoutKey(state.analyses, action.id),
        notes: withoutKey(state.notes, action.id),
        selectedDocId:
          state.selectedDocId === action.id ? (documents[0]?.doc.document_id ?? null) : state.selectedDocId,
      };
    }

    case "setDocLabel":
      return {
        ...state,
        documents: state.documents.map((d) => (d.doc.document_id === action.id ? { ...d, label: action.label } : d)),
      };

    case "setConfirmation":
      return { ...state, confirmations: { ...state.confirmations, [action.key]: action.value } };

    case "startAnalysis":
      return {
        ...state,
        step: "review",
        analyzedJob: action.job,
        handovers: {},
        analyses: Object.fromEntries(action.docIds.map((id) => [id, { state: "queued" } as AnalysisEntry])),
        selectedDocId: action.docIds.includes(state.selectedDocId ?? "") ? state.selectedDocId : (action.docIds[0] ?? null),
      };

    case "queueAnalysis":
      return { ...state, analyses: { ...state.analyses, [action.docId]: { state: "queued" } } };

    case "analysisUpdate":
      if (!(action.docId in state.analyses)) return state; // document was removed meanwhile
      return { ...state, analyses: { ...state.analyses, [action.docId]: action.entry } };

    case "selectDoc":
      return { ...state, selectedDocId: action.id };

    case "setNote":
      return { ...state, notes: { ...state.notes, [action.docId]: action.text } };

    case "appendNote": {
      const current = state.notes[action.docId] ?? "";
      const joined = current.trim() ? `${current.replace(/\s+$/, "")}\n${action.text}` : action.text;
      return { ...state, notes: { ...state.notes, [action.docId]: joined } };
    }

    case "recordHandover":
      return { ...state, handovers: { ...state.handovers, [action.key]: { handoverId: action.handoverId } } };

    case "loadDemo":
      return {
        ...initialState,
        requirements: action.job.requirements.map((r) => ({ ...r })),
        jobTitle: action.job.title,
        documents: action.docs.map((doc) => ({ doc, label: defaultCandidateLabel(doc.filename) })),
        demoNotice: action.notice,
        step: "job",
      };

    case "reset":
      return { ...initialState, requirements: [{ id: newRequirementId(), label: "", description: "" }] };

    default:
      return state;
  }
}

export function handoverKey(docId: string, requirementId: string): string {
  return `${docId}::${requirementId}`;
}
