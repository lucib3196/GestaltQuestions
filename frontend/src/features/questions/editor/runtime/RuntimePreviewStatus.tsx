import { type QuestionRuntimeResponse, runtimeMeta } from "../../runtime";

type Props = {
  runtime: QuestionRuntimeResponse;
  saving: boolean;
  onMakeDefault: () => void;
};

/** Explain the preview override and offer an explicit persistent change. */
export function RuntimePreviewStatus({
  runtime,
  saving,
  onMakeDefault,
}: Props) {
  const { label } = runtimeMeta[runtime.language];
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-4 py-2 text-sm">
      <span className="break-all text-text-muted">
        Previewing {label} · <code>{runtime.entry}</code> ·{" "}
        <code>{runtime.func_name}()</code>
      </span>
      {!runtime.is_default && (
        <button
          type="button"
          disabled={saving}
          onClick={onMakeDefault}
          className="rounded-md border border-border-strong px-3 py-1.5 font-medium text-text hover:bg-surface-muted disabled:opacity-50"
        >
          {saving ? "Saving…" : `Make ${label} default`}
        </button>
      )}
    </div>
  );
}
