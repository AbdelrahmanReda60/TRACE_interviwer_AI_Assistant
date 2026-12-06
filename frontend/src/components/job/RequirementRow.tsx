import { MAX_DESCRIPTION_CHARS, MAX_LABEL_CHARS, type DraftRequirement } from "../../lib/requirements";
import { Icon } from "../common/Icon";

export function RequirementRow({
  requirement,
  index,
  total,
  error,
  showError,
  onChange,
  onRemove,
  onMove,
}: {
  requirement: DraftRequirement;
  index: number;
  total: number;
  error?: string;
  showError: boolean;
  onChange: (patch: Partial<Omit<DraftRequirement, "id">>) => void;
  onRemove: () => void;
  onMove: (direction: -1 | 1) => void;
}) {
  const labelId = `req-label-${requirement.id}`;
  const descId = `req-desc-${requirement.id}`;
  const errorId = `req-error-${requirement.id}`;
  const visibleError = showError && error;
  return (
    <li className={`requirement-row${visibleError ? " requirement-row--invalid" : ""}`}>
      <span className="requirement-row__number" aria-hidden="true">
        {index + 1}
      </span>
      <div className="requirement-row__fields">
        <label htmlFor={labelId} className="field-label">
          Requirement {index + 1}
        </label>
        <input
          id={labelId}
          className="input"
          value={requirement.label}
          maxLength={MAX_LABEL_CHARS}
          placeholder="e.g. Python programming"
          onChange={(e) => onChange({ label: e.target.value })}
          aria-invalid={visibleError ? true : undefined}
          aria-describedby={visibleError ? errorId : undefined}
        />
        <label htmlFor={descId} className="field-label field-label--secondary">
          What counts as evidence? <span className="optional">(optional)</span>
        </label>
        <textarea
          id={descId}
          className="input input--textarea"
          rows={2}
          value={requirement.description}
          maxLength={MAX_DESCRIPTION_CHARS}
          placeholder="e.g. Writes Python for scripting, automation or applications"
          onChange={(e) => onChange({ description: e.target.value })}
        />
        {visibleError && (
          <p id={errorId} className="field-error">
            <Icon name="error" size={14} /> {error}
          </p>
        )}
      </div>
      <div className="requirement-row__actions">
        <button
          type="button"
          className="icon-button"
          onClick={() => onMove(-1)}
          disabled={index === 0}
          aria-label={`Move requirement ${index + 1} up`}
        >
          <Icon name="arrowUp" size={16} />
        </button>
        <button
          type="button"
          className="icon-button"
          onClick={() => onMove(1)}
          disabled={index === total - 1}
          aria-label={`Move requirement ${index + 1} down`}
        >
          <Icon name="arrowDown" size={16} />
        </button>
        <button
          type="button"
          className="icon-button icon-button--danger"
          onClick={onRemove}
          aria-label={`Remove requirement ${index + 1}${requirement.label ? `: ${requirement.label}` : ""}`}
        >
          <Icon name="trash" size={16} />
        </button>
      </div>
    </li>
  );
}
