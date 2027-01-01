import clsx from "clsx";

import { type QuestionRuntimeLanguage, runtimeMeta } from "../../runtime";

export type RuntimeToggleValue = QuestionRuntimeLanguage;

type RuntimeToggleProps = {
  defaultLanguage: RuntimeToggleValue | null;
  value: RuntimeToggleValue | null;
  options?: RuntimeToggleValue[];
  onChange: (next: RuntimeToggleValue) => void;
};

export function RuntimeToggle({
  defaultLanguage,
  value,
  options = [],
  onChange,
}: RuntimeToggleProps) {
  if (!options.length) return null;

  return (
    <div className="flex min-w-fit items-center gap-2">
      <span className="hidden text-xs font-semibold uppercase text-text-soft sm:inline">
        Run with
      </span>

      <div
        role="group"
        aria-label="Execution runtime"
        className="inline-flex h-9 items-center gap-1 rounded-md bg-surface-muted p-1"
      >
        {options.map((runtime) => {
          const active = runtime === value;
          const { icon: Icon, label } = runtimeMeta[runtime];

          return (
            <button
              key={runtime}
              type="button"
              aria-pressed={active}
              onClick={() => onChange(runtime)}
              className={clsx(
                "inline-flex h-7 items-center justify-center gap-1.5 rounded-md px-1 text-sm sm:px-3 font-semibold transition-colors",
                active
                  ? "bg-surface-strong text-accent shadow-sm"
                  : "text-text-muted hover:bg-surface-secondary hover:text-text",
              )}
            >
              <Icon aria-hidden="true" className="size-4" />
              {label}
              {runtime === defaultLanguage && (
                <span className="rounded-full border border-border-strong px-1.5 text-[10px] font-medium text-text-muted">
                  Default
                </span>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}
