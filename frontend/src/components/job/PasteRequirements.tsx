import { useMemo, useState } from "react";
import { parseRequirementLines } from "../../lib/requirements";
import { plural } from "../../lib/format";

/** Paste a whole list (one requirement per line) instead of typing each one. */
export function PasteRequirements({
  remaining,
  onAdd,
}: {
  remaining: number;
  onAdd: (items: { label: string; description: string }[]) => void;
}) {
  const [text, setText] = useState("");
  const parsed = useMemo(() => parseRequirementLines(text), [text]);
  const tooMany = parsed.length > remaining;

  return (
    <details className="paste-box">
      <summary>Paste a list of requirements instead</summary>
      <div className="paste-box__body">
        <label htmlFor="paste-requirements" className="field-label">
          One requirement per line. Optionally add a description after a colon.
        </label>
        <textarea
          id="paste-requirements"
          className="input input--textarea"
          rows={5}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={"Python programming: scripting, automation or applications\nSoftware testing: unit or integration tests\nTeam collaboration"}
          aria-describedby="paste-hint"
        />
        <p id="paste-hint" className="hint">
          {parsed.length === 0
            ? "Bullets and numbering are removed automatically."
            : tooMany
              ? `That is ${plural(parsed.length, "requirement")}; only ${remaining} more can be added.`
              : `${plural(parsed.length, "requirement")} will be added. You can edit them afterwards.`}
        </p>
        <button
          type="button"
          className="btn btn--secondary"
          disabled={parsed.length === 0 || tooMany}
          onClick={() => {
            onAdd(parsed);
            setText("");
          }}
        >
          Add {parsed.length > 0 ? plural(parsed.length, "requirement") : "requirements"}
        </button>
      </div>
    </details>
  );
}
