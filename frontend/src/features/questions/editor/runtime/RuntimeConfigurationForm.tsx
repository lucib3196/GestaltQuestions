import { useState } from "react";

import {
  type QuestionRuntimeLanguage as Language,
  type QuestionRuntimeResponse as Runtime,
  type QuestionRuntimeSettings as Settings,
  runtimeMeta,
} from "../../runtime";

type Props = {
  language: Language;
  runtime?: Runtime;
  filenames: string[];
  saving: boolean;
  onDirty: (dirty: boolean) => void;
  onSave: (settings: Settings) => Promise<boolean>;
  onReset: () => Promise<boolean>;
};

const sources = {
  manual: "Custom configuration",
  inferred: "Automatically detected",
  config_file: "Legacy configuration",
};
const field =
  "mt-1 block w-full rounded-md border border-border-strong bg-surface px-3 py-2 text-text focus:outline-accent";

/** Keep edits local until the author saves this language. */
export function RuntimeConfigurationForm({
  language,
  runtime,
  filenames,
  saving,
  onDirty,
  onSave,
  onReset,
}: Props) {
  const { label, extension, conventionalEntry } = runtimeMeta[language];
  const files = filenames.filter((name) => name.endsWith(extension));
  const conventional = files.includes(conventionalEntry);
  const initial = {
    entry: runtime?.entry ?? (conventional ? conventionalEntry : ""),
    func_name: runtime?.func_name ?? "generate",
    enabled: runtime?.enabled ?? true,
  };
  const [draft, setDraft] = useState(initial);
  function changed(next: typeof initial) {
    return (
      next.entry !== initial.entry ||
      next.func_name !== initial.func_name ||
      next.enabled !== initial.enabled
    );
  }
  function update(patch: Partial<typeof initial>) {
    const next = { ...draft, ...patch };
    setDraft(next);
    onDirty(changed(next));
  }
  const valid = files.includes(draft.entry) && !!draft.func_name.trim();
  return (
    <form
      onSubmit={async (event) => {
        event.preventDefault();
        if (!valid || saving) return;
        if (
          await onSave({
            ...draft,
            func_name: draft.func_name.trim(),
            is_default: draft.enabled && !!runtime?.is_default,
          })
        ) {
          onDirty(false);
        }
      }}
    >
      <fieldset disabled={saving} className="space-y-4 text-sm">
        <div className="flex items-center justify-between gap-2">
          <span className="text-text-muted">
            {runtime ? sources[runtime.source] : "Not configured"}
          </span>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              className="accent-accent"
              checked={draft.enabled}
              onChange={(e) => update({ enabled: e.target.checked })}
            />
            Enabled
          </label>
        </div>
        <label className="block">
          Entry file
          <select
            className={field}
            value={draft.entry}
            onChange={(e) => update({ entry: e.target.value })}
            required
          >
            <option value="">Select an entry file</option>
            {draft.entry && !files.includes(draft.entry) && (
              <option disabled value={draft.entry}>
                {draft.entry} (missing)
              </option>
            )}
            {files.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>
        {!files.length && (
          <p className="text-text-muted">
            Upload a {extension} file to configure {label}.
          </p>
        )}
        <label className="block">
          Function name
          <input
            className={field}
            value={draft.func_name}
            onChange={(e) => update({ func_name: e.target.value })}
            required
          />
        </label>
        {!draft.func_name.trim() && <p role="alert">Enter a function name.</p>}
        {!draft.enabled && runtime?.is_default && (
          <p role="status">
            Disabling the default will use the remaining enabled runtime, if
            available.
          </p>
        )}
        <div className="flex flex-wrap items-center gap-3 border-t border-border pt-4">
          {runtime && runtime.source !== "inferred" && conventional && (
            <button
              type="button"
              className="text-accent"
              onClick={async () => {
                if (
                  globalThis.confirm(
                    `Restore ${conventionalEntry} and generate()? This replaces custom settings and enables ${label}.`,
                  ) &&
                  (await onReset())
                )
                  onDirty(false);
              }}
            >
              Restore automatic settings
            </button>
          )}
          <button
            type="submit"
            className="ml-auto rounded-md bg-accent px-3 py-2 font-semibold text-bg disabled:opacity-50"
            disabled={!valid || (!!runtime && !changed(draft))}
          >
            Save {label} settings
          </button>
        </div>
      </fieldset>
    </form>
  );
}
