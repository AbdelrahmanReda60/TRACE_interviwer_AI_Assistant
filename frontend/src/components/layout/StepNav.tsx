import { STEPS, type Step } from "../../state/workflow";

export function StepNav({
  current,
  canVisit,
  onSelect,
}: {
  current: Step;
  canVisit: (step: Step) => boolean;
  onSelect: (step: Step) => void;
}) {
  const currentIndex = STEPS.findIndex((s) => s.id === current);
  return (
    <nav className="step-nav" aria-label="Workflow steps">
      <ol>
        {STEPS.map((step, index) => {
          const state = index < currentIndex ? "done" : index === currentIndex ? "current" : "upcoming";
          const enabled = canVisit(step.id) && step.id !== current;
          return (
            <li key={step.id} className={`step-nav__item step-nav__item--${state}`}>
              <button
                type="button"
                className="step-nav__button"
                onClick={() => onSelect(step.id)}
                disabled={!enabled}
                aria-current={step.id === current ? "step" : undefined}
              >
                <span className="step-nav__number" aria-hidden="true">
                  {index + 1}
                </span>
                <span className="step-nav__text">
                  <span className="visually-hidden">Step {index + 1}: </span>
                  {step.title}
                  {state === "done" && <span className="visually-hidden"> (completed)</span>}
                </span>
              </button>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
