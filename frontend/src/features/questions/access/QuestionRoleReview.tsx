import { useEffect, useRef } from "react";

import { accessLabels } from "../../access/components/accessLevels";
import type { ActiveReview } from "./useQuestionSharePreview";

export type ReviewProps = {
  review: ActiveReview;
  saving: boolean;
  canConfirm: boolean;
  onRetry: () => void;
  onCancel: () => void;
  onConfirm: () => void;
};

function Comparison({
  review,
}: {
  review: Extract<ActiveReview, { status: "ready" }>;
}) {
  const { preview, change } = review;
  if (!preview.proposed_direct || !preview.after) return null;
  const name = change.person.name.trim() || "Unnamed collaborator";
  const rows = [
    {
      label: "Role granted here",
      before: preview.direct,
      after: preview.proposed_direct,
    },
    {
      label: `What ${name} can do`,
      before: preview.before,
      after: preview.after,
    },
  ];
  return (
    <table className="w-full table-fixed text-left text-sm">
      <thead className="text-xs text-text-muted">
        <tr>
          <th className="w-2/5">
            <span className="sr-only">Permission</span>
          </th>
          <th>Current</th>
          <th>After change</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.label}>
            <th scope="row" className="wrap-anywhere py-2 pr-2 font-medium">
              {row.label}
            </th>
            <td className="pr-2 text-text-muted">{accessLabels[row.before]}</td>
            <td className="font-semibold text-accent">
              {accessLabels[row.after]}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** Share preview status and controls between inline changes and removals. */
export function QuestionRoleReview({
  review,
  saving,
  canConfirm,
  onRetry,
  onCancel,
  onConfirm,
}: ReviewProps) {
  const removing = review.change.proposed === null;
  const cancel = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!removing) cancel.current?.focus();
  }, [removing]);
  return (
    <section
      aria-label={removing ? "Removal preview" : "Review changes"}
      className="space-y-3 rounded-md border border-accent/30 bg-accent/5 p-4 text-sm"
    >
      {!removing && <h4 className="font-semibold">Review changes</h4>}
      {review.status === "loading" && (
        <p role="status">Checking what will change…</p>
      )}
      {review.status === "error" && (
        <div role="alert">
          {review.message}{" "}
          <button
            type="button"
            onClick={onRetry}
            className="font-semibold text-accent underline"
          >
            Retry
          </button>
        </div>
      )}
      {review.status === "ready" && (
        <>
          <Comparison review={review} />
          <div role="status" className="space-y-1 wrap-anywhere">
            <p className="font-medium">{review.outcome.summary}</p>
            {review.outcome.explanation && (
              <p className="text-text-muted">{review.outcome.explanation}</p>
            )}
            {saving && <p>Saving changes…</p>}
          </div>
        </>
      )}
      <div className="flex flex-wrap justify-end gap-3 font-semibold">
        <button
          type="button"
          ref={cancel}
          data-autofocus
          disabled={saving}
          onClick={onCancel}
          className="rounded-md border border-border-strong px-4 py-2 hover:bg-surface-secondary focus-visible:outline-accent"
        >
          Cancel
        </button>
        <button
          type="button"
          disabled={review.status !== "ready" || !canConfirm || saving}
          onClick={onConfirm}
          className={
            removing
              ? "rounded-md bg-red-700 px-4 py-2 text-white hover:bg-red-800 disabled:opacity-50"
              : "rounded-md bg-accent px-4 py-2 text-bg disabled:opacity-60"
          }
        >
          {removing ? "Remove permission" : "Save change"}
        </button>
      </div>
    </section>
  );
}
