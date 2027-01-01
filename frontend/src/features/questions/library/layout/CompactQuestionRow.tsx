import { Bookmark } from "lucide-react";

import type { TableColumn, TableRow } from "../../../../shared/table";
import { useTableBaseContext } from "../../../../shared/table";
import { useQuestionBookmarks } from "../../bookmarks/questionBookmarksContext";
import type { QuestionTableBaseSchema } from "../../tables/columnConfig";

const primary = new Set([
  "access_levels",
  "access",
  "granted_to_emails",
  "status",
]);
type Props<S extends QuestionTableBaseSchema> = {
  row: TableRow<S>;
  columns: TableColumn<S>[];
  onOpen: () => void;
  bookmarksView: boolean;
};

export function CompactQuestionRow<S extends QuestionTableBaseSchema>({
  row,
  columns,
  onOpen,
  bookmarksView,
}: Props<S>) {
  const id = row.question_id;
  const title = row.title ?? "Untitled question";
  const checked = useTableBaseContext((s) => s.selectedIds.includes(id));
  const toggle = useTableBaseContext((s) => s.toggleSelectedId);
  const refresh = useTableBaseContext((s) => s.refreshRows);
  const { bookmarkedQuestionIds, pendingQuestionIds, loading, toggleBookmark } =
    useQuestionBookmarks();
  const bookmarked = bookmarkedQuestionIds.has(id);
  const fields = columns.filter((c) => c.key !== "select" && c.key !== "title");
  const secondary = fields.filter((c) => !primary.has(String(c.key)));
  function field(column: TableColumn<S>) {
    return (
      <div
        key={String(column.key)}
        className="min-w-0 max-w-full wrap-anywhere"
      >
        <dt className="mb-1 text-xs text-text-muted">{column.label}</dt>
        <dd>{column.render?.(row)}</dd>
      </div>
    );
  }

  return (
    <li className="min-w-0 py-2 text-sm has-checked:bg-accent/10">
      <div className="flex items-start gap-1">
        <label className="grid size-11 shrink-0 place-items-center">
          <input
            type="checkbox"
            aria-label={`Select ${title}`}
            checked={checked}
            className="size-4 accent-accent"
            onChange={() => toggle(id)}
          />
        </label>
        <button
          type="button"
          className="min-h-11 min-w-0 flex-1 text-left text-base font-semibold wrap-anywhere hover:text-accent focus-visible:outline-accent"
          onClick={onOpen}
        >
          {title}
        </button>
        <button
          type="button"
          aria-label={`Bookmark ${title}`}
          aria-pressed={bookmarked}
          className="grid size-11 shrink-0 place-items-center text-text-muted hover:text-accent focus-visible:outline-accent aria-pressed:text-accent disabled:opacity-50"
          disabled={loading || pendingQuestionIds.has(id)}
          onClick={async () => {
            await toggleBookmark(id);
            if (bookmarksView) refresh();
          }}
        >
          <Bookmark
            className="size-5"
            aria-hidden="true"
            fill={bookmarked ? "currentColor" : "none"}
          />
        </button>
      </div>
      <dl className="flex flex-wrap gap-3 pr-2 pl-12">
        {fields.filter((c) => primary.has(String(c.key))).map(field)}
      </dl>
      {secondary.length > 0 && (
        <details className="ml-12">
          <summary className="cursor-pointer py-3 text-accent focus-visible:outline-accent">
            Details<span className="sr-only"> for {title}</span>
          </summary>
          <dl className="space-y-2 pb-2">{secondary.map(field)}</dl>
        </details>
      )}
    </li>
  );
}
