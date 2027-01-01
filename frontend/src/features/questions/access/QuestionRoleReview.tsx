import { ArrowRight } from "lucide-react";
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
      className={
        removing ? "space-y-4 text-sm" : "space-y-3 pt-1 text-sm sm:ml-13"
      }
    >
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
        <div role="status" className="space-y-1.5 wrap-anywhere">
          {review.preview.proposed_direct && (
            <p className="flex flex-wrap items-center gap-2 font-medium">
              <span className="text-text-muted">
                {accessLabels[review.preview.direct]}
              </span>
              <ArrowRight
                aria-hidden="true"
                className="size-4 text-text-muted"
              />
              <span className="sr-only">Changing to</span>
              <span className="font-semibold text-accent">
                {accessLabels[review.preview.proposed_direct]}
              </span>
            </p>
          )}
          {review.outcome.summary && (
            <p className="text-text-muted">{review.outcome.summary}</p>
          )}
          {saving && <p>Saving changes…</p>}
        </div>
      )}
      <div className="flex flex-wrap justify-end gap-3 font-semibold">
        <button
          type="button"
          ref={cancel}
          data-autofocus
          disabled={saving}
          onClick={onCancel}
          className="rounded-md px-4 py-2 text-text-muted hover:bg-surface-secondary hover:text-text focus-visible:outline-accent"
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
