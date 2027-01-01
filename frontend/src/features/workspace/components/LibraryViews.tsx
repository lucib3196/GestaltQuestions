import type { LibraryOption } from "../useLibraryView";

type LibraryViewsProps<T extends string> = {
  label: string;
  options: readonly LibraryOption<T>[];
  value: T;
  onChange: (value: T) => void;
};

export function LibraryViews<T extends string>({
  label,
  options,
  value,
  onChange,
}: LibraryViewsProps<T>) {
  return (
    <>
      <select
        aria-label={label}
        value={value}
        className="min-h-11 w-full rounded-md border border-border-strong bg-surface-strong px-3 text-sm font-semibold focus-visible:outline-accent md:hidden"
        onChange={(event) => {
          const option = options.find((item) => item.id === event.target.value);
          if (option) onChange(option.id);
        }}
      >
        {options.map((option) => (
          <option key={option.id} value={option.id}>
            {option.label}
          </option>
        ))}
      </select>
      <div
        role="group"
        aria-label={label}
        className="hidden flex-wrap gap-5 border-b border-border-strong md:flex"
      >
        {options.map((option) => (
          <button
            key={option.id}
            type="button"
            aria-pressed={value === option.id}
            onClick={() => onChange(option.id)}
            className="-mb-px min-h-11 border-b-2 border-transparent px-2 py-3 text-sm font-medium text-text-muted hover:text-text focus-visible:outline-2 focus-visible:outline-accent aria-pressed:border-accent aria-pressed:font-bold aria-pressed:text-text"
          >
            {option.label}
          </button>
        ))}
      </div>
    </>
  );
}
