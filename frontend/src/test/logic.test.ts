import { describe, expect, it } from "vitest";
import type { CoverageSummary, DocumentSegment } from "../api/types";
import { chunk, extensionOf } from "../lib/files";
import { coverageFormulaText, formatPercent } from "../lib/format";
import { highlightSegments } from "../lib/highlight";
import { defaultCandidateLabel, parseRequirementLines, toJobPayload, validateJob } from "../lib/requirements";
import { initialState, reducer } from "../state/workflow";

describe("parseRequirementLines", () => {
  it("splits pasted lists, strips bullets and separates descriptions", () => {
    const parsed = parseRequirementLines(
      "- Python programming: scripting or automation\n2) Software testing - unit tests\n\n• Team collaboration\n",
    );
    expect(parsed).toEqual([
      { label: "Python programming", description: "scripting or automation" },
      { label: "Software testing", description: "unit tests" },
      { label: "Team collaboration", description: "" },
    ]);
  });

  it("keeps hyphenated words intact", () => {
    expect(parseRequirementLines("Test-driven development")).toEqual([{ label: "Test-driven development", description: "" }]);
  });
});

describe("validateJob", () => {
  const req = (id: string, label: string) => ({ id, label, description: "" });

  it("requires a title and at least one named requirement", () => {
    const result = validateJob("", []);
    expect(result.valid).toBe(false);
    expect(result.titleError).toBeTruthy();
    expect(result.listError).toBeTruthy();
  });

  it("flags empty and duplicate requirements", () => {
    const result = validateJob("Dev", [req("a", "Python"), req("b", " python "), req("c", "")]);
    expect(result.valid).toBe(false);
    expect(result.requirementErrors.b).toMatch(/duplicates/);
    expect(result.requirementErrors.c).toMatch(/name/);
  });

  it("enforces the maximum", () => {
    const many = Array.from({ length: 13 }, (_, i) => req(`r${i}`, `Req ${i}`));
    expect(validateJob("Dev", many, 12).listError).toMatch(/at most 12/);
  });

  it("builds a trimmed payload", () => {
    expect(toJobPayload(" Dev ", [{ id: "a", label: " Python ", description: " x " }])).toEqual({
      title: "Dev",
      requirements: [{ id: "a", label: "Python", description: "x" }],
    });
  });
});

describe("highlightSegments", () => {
  const segments: DocumentSegment[] = [
    { kind: "line", index: 1, label: "Line 1", text: "Hello world", heading: null },
    { kind: "line", index: 2, label: "Line 2", text: "Python developer", heading: null },
  ];

  it("maps backend offsets (segments joined by newlines) onto segments", () => {
    // "Hello world\nPython developer": "world\nPython" spans offsets 6..18
    const parts = highlightSegments(segments, { start: 6, end: 18 });
    expect(parts[0]).toEqual([
      { text: "Hello ", highlighted: false },
      { text: "world", highlighted: true },
    ]);
    expect(parts[1]).toEqual([
      { text: "Python", highlighted: true },
      { text: " developer", highlighted: false },
    ]);
  });

  it("returns plain text without a range", () => {
    expect(highlightSegments(segments, null)[1]).toEqual([{ text: "Python developer", highlighted: false }]);
  });
});

describe("formatting helpers", () => {
  it("explains the coverage formula with real numbers", () => {
    const coverage = { found: 3, total_requirements: 5, percent: 60 } as CoverageSummary;
    expect(coverageFormulaText(coverage)).toBe("Found ÷ All requirements × 100 = 3 ÷ 5 × 100 = 60%");
    expect(formatPercent(33.3)).toBe("33.3%");
  });

  it("derives neutral defaults", () => {
    expect(defaultCandidateLabel("C-01_Amira_Hassan_SYNTHETIC.txt")).toBe("C-01 Amira Hassan SYNTHETIC");
    expect(extensionOf("cv.final.PDF")).toBe(".pdf");
    expect(extensionOf("README")).toBe("");
    expect(chunk([1, 2, 3], 2)).toEqual([[1, 2], [3]]);
  });
});

describe("workflow reducer", () => {
  it("clears confirmations when the setup changes", () => {
    let state = reducer(initialState, { type: "setConfirmation", key: "requirements", value: true });
    state = reducer(state, { type: "setConfirmation", key: "synthetic", value: true });
    state = reducer(state, { type: "setJobTitle", title: "New title" });
    expect(state.confirmations).toEqual({ requirements: false, synthetic: false });
  });

  it("replaces an untouched empty row when pasting requirements", () => {
    const state = reducer(initialState, { type: "addRequirements", items: [{ label: "SQL", description: "" }] });
    expect(state.requirements.map((r) => r.label)).toEqual(["SQL"]);
  });
});
