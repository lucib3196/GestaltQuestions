import { ArrowRight, Bookmark } from "lucide-react";

import { getStatusLabel, normalizeStatus } from "../../../../shared/status";
import { accessLabels } from "../../../access/components/accessLevels";
import {
  getCollectionColor,
  getCollectionIcon,
} from "../../detail/components/customization/customization";
import type { ListedCollection } from "../types";
import type { CollectionCardProps } from "./CollectionCard";

type Props = CollectionCardProps & { collection: ListedCollection };

export function WorkspaceCollectionCard({
  collection,
  onOpen,
  isBookmarked = false,
  bookmarkDisabled,
  onToggleBookmark,
}: Props) {
  const { id, title, description, customization, recipientRole, question_ids } =
    collection;
  const Icon = getCollectionIcon(customization?.icon);
  const color = getCollectionColor(customization?.color);
  const status = normalizeStatus(collection.status);
  const count = question_ids.length;
  return (
    <article className="flex min-w-0 flex-col gap-4 rounded-lg border border-border-strong bg-surface p-4">
      <div className="flex min-w-0 items-start gap-3">
        <span
          style={{
            color,
            backgroundColor: `color-mix(in srgb, ${color} 12%, transparent)`,
          }}
          className="grid size-11 shrink-0 place-items-center rounded-md"
        >
          <Icon className="size-6" aria-hidden="true" />
        </span>
        <div className="min-w-0 flex-1 wrap-anywhere">
          <h2 className="text-lg font-bold">{title}</h2>
          {description?.trim() && (
            <p className="mt-1 line-clamp-2 text-sm whitespace-pre-line text-text-muted">
              {description}
            </p>
          )}
        </div>
        {id && status === "published" && onToggleBookmark && (
          <button
            type="button"
            aria-pressed={isBookmarked}
            disabled={bookmarkDisabled}
            aria-label={
              isBookmarked
                ? `Remove bookmark from ${title}`
                : `Bookmark ${title}`
            }
            onClick={() => onToggleBookmark(collection)}
            className="grid size-11 shrink-0 place-items-center rounded-md text-text-muted hover:bg-surface-secondary focus-visible:outline-accent aria-pressed:text-accent disabled:opacity-50"
          >
            <Bookmark
              className="size-5"
              aria-hidden="true"
              fill={isBookmarked ? "currentColor" : "none"}
            />
          </button>
        )}
      </div>
      <div className="mt-auto flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-border pt-2 text-sm">
        <span className="text-text-muted">
          {count} {count === 1 ? "question" : "questions"}
        </span>
        <span
          className={`inline-flex items-center gap-2 rounded-full px-2 py-1 text-xs font-medium ${status === "published" ? "bg-approval-muted text-approval" : "bg-surface-secondary text-text-muted"}`}
        >
          <span
            aria-hidden="true"
            className="size-1.5 rounded-full bg-current"
          />
          {getStatusLabel(status)}
        </span>
        {recipientRole && <span>{accessLabels[recipientRole]}</span>}
        <button
          type="button"
          disabled={!id}
          onClick={() => onOpen(collection)}
          className="ml-auto inline-flex min-h-11 items-center gap-1 font-semibold text-accent hover:underline focus-visible:outline-accent"
        >
          Open<span className="sr-only"> collection {title}</span>
          <ArrowRight className="size-4" aria-hidden="true" />
        </button>
      </div>
    </article>
  );
}
