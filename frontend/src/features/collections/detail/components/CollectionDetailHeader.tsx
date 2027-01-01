import { Edit3, Plus, RotateCcw, Send, Users } from "lucide-react";

import type { Status } from "../../api";

type CollectionDetailHeaderProps = {
  title: string;
  canAddQuestions: boolean;
  canManageAccess: boolean;
  canUpdate: boolean;
  status: Status;
  isUpdatingStatus: boolean;
  onAddQuestions: () => void;
  onManageAccess: () => void;
  onEditDetails: () => void;
  onToggleStatus: () => void;
};

export function CollectionDetailHeader({
  canAddQuestions,
  canManageAccess,
  canUpdate,
  status,
  isUpdatingStatus,
  onAddQuestions,
  onManageAccess,
  onEditDetails,
  onToggleStatus,
}: CollectionDetailHeaderProps) {
  return (
    <div className="flex flex-col gap-8 xl:flex-row xl:items-center xl:justify-between">
      <div className="flex flex-wrap gap-3">
        {canAddQuestions && (
          <button
            type="button"
            onClick={onAddQuestions}
            className="inline-flex h-12 items-center justify-center gap-3 rounded-md bg-accent px-6 text-sm font-semibold text-bg shadow-sm transition hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/40"
          >
            <Plus className="size-5" aria-hidden="true" />
            Add questions
          </button>
        )}
        {canManageAccess && (
          <button
            type="button"
            aria-haspopup="dialog"
            onClick={onManageAccess}
            className="inline-flex h-12 items-center justify-center gap-3 rounded-md border border-border bg-surface-secondary px-6 text-sm font-semibold text-text-muted shadow-sm transition hover:border-border-strong hover:text-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/40"
          >
            <Users className="size-5" aria-hidden="true" />
            Manage access
          </button>
        )}
        {canUpdate && (
          <button
            type="button"
            onClick={onEditDetails}
            className="inline-flex h-12 items-center justify-center gap-3 rounded-md border border-border bg-surface-secondary px-6 text-sm font-semibold text-text-muted shadow-sm transition hover:border-border-strong hover:text-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/40"
          >
            <Edit3 className="size-5" aria-hidden="true" />
            Edit details
          </button>
        )}
        {canUpdate && (
          <button
            type="button"
            onClick={onToggleStatus}
            disabled={isUpdatingStatus}
            className={
              status === "published"
                ? "inline-flex h-12 items-center justify-center gap-3 rounded-md border border-border bg-surface-secondary px-6 text-sm font-semibold text-text-muted shadow-sm transition hover:border-border-strong hover:text-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/40 disabled:cursor-not-allowed disabled:opacity-50"
                : "inline-flex h-12 items-center justify-center gap-3 rounded-md bg-accent px-6 text-sm font-semibold text-bg shadow-sm transition hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/40 disabled:cursor-not-allowed disabled:opacity-50"
            }
          >
            {status === "published" ? (
              <RotateCcw className="size-5" aria-hidden="true" />
            ) : (
              <Send className="size-5" aria-hidden="true" />
            )}
            {isUpdatingStatus
              ? "Updating..."
              : status === "published"
                ? "Make draft"
                : "Publish"}
          </button>
        )}
      </div>
    </div>
  );
}
