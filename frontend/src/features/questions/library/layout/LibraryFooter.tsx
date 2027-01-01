import { ChevronLeft, ChevronRight } from "lucide-react";
import { useRef, useState } from "react";

import { useTableBaseContext } from "../../../../shared/table";

const control =
  "min-h-10 rounded-md border border-border-strong bg-surface px-3 text-text focus-visible:outline-accent disabled:opacity-40";

export function LibraryFooter({
  count,
  hasNextPage,
}: {
  count: number;
  hasNextPage: boolean;
}) {
  const page = useTableBaseContext((s) => s.page);
  const setPage = useTableBaseContext((s) => s.setPage);
  const size = useTableBaseContext((s) => s.rowsPerPage);
  const setSize = useTableBaseContext((s) => s.setRowsPerPage);
  const [draft, setDraft] = useState<string | null>(null);
  const select = useRef<HTMLSelectElement>(null);
  const sizes = [...new Set([5, 10, 20, 25, 50, size])].sort((a, b) => a - b);
  const offset = page * size;
  const valid = Number.isSafeInteger(Number(draft)) && Number(draft) > 0;
  function cancel() {
    setDraft(null);
    requestAnimationFrame(() => select.current?.focus());
  }

  return (
    <nav
      aria-label="Question pages"
      className="flex flex-wrap items-center gap-3 text-sm text-text-muted"
    >
      <span className="mr-auto">
        {count > 0 && `${offset + 1}–${offset + count}`}
      </span>
      {draft === null ? (
        <label className="flex items-center gap-2">
          Rows per page
          <select
            ref={select}
            className={control}
            value={size}
            onChange={(event) => {
              if (event.target.value === "custom") setDraft(String(size));
              else setSize(Number(event.target.value));
            }}
          >
            {sizes.map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
            <option value="custom">Custom…</option>
          </select>
        </label>
      ) : (
        <form
          className="flex flex-wrap items-center gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            if (valid) {
              setSize(Number(draft));
              cancel();
            }
          }}
        >
          <label>
            Rows per page{" "}
            <input
              type="number"
              aria-label="Custom rows per page"
              min={1}
              step={1}
              required
              autoFocus
              className={`${control} w-24`}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Escape") cancel();
              }}
            />
          </label>
          <button type="submit" className={control} disabled={!valid}>
            Apply
          </button>
          <button type="button" className={control} onClick={cancel}>
            Cancel
          </button>
        </form>
      )}
      <div className="flex items-center gap-3">
        <button
          type="button"
          className={control}
          disabled={page === 0}
          onClick={() => setPage(page - 1)}
        >
          <ChevronLeft aria-hidden="true" className="size-4" />
          <span className="sr-only">Previous</span>
        </button>
        <span>Page {page + 1}</span>
        <button
          type="button"
          className={control}
          disabled={!hasNextPage}
          onClick={() => setPage(page + 1)}
        >
          <span className="sr-only">Next</span>
          <ChevronRight aria-hidden="true" className="size-4" />
        </button>
      </div>
    </nav>
  );
}
