import { useEffect, useState } from "react";

const DEFAULT_ROWS_PER_PAGE_OPTIONS = [5, 10, 20, 25, 50];

type TableFooterProps = {
  from: number;
  to: number;
  hasNextPage: boolean;
  page: number;
  rowsPerPage: number;
  rowsPerPageOptions?: number[];
  onRowsPerPageChange: (rowsPerPage: number) => void;
  onPreviousPage: () => void;
  onNextPage: () => void;
};

export function TableFooter({
  from,
  to,
  hasNextPage,
  page,
  rowsPerPage,
  rowsPerPageOptions = DEFAULT_ROWS_PER_PAGE_OPTIONS,
  onRowsPerPageChange,
  onPreviousPage,
  onNextPage,
}: TableFooterProps) {
  const [customRowsPerPage, setCustomRowsPerPage] = useState(
    String(rowsPerPage),
  );
  const normalizedOptions = Array.from(
    new Set(
      [...rowsPerPageOptions, rowsPerPage]
        .filter((option) => Number.isFinite(option) && option > 0)
        .map((option) => Math.floor(option)),
    ),
  ).sort((left, right) => left - right);

  useEffect(() => {
    setCustomRowsPerPage(String(rowsPerPage));
  }, [rowsPerPage]);

  return (
    <div className="mt-3 flex flex-wrap items-center justify-between gap-3 text-sm text-text-muted">
      <div>
        {from}-{to}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <label htmlFor="rowsPerPage">Rows:</label>
        <select
          id="rowsPerPage"
          className="rounded-md border border-border bg-surface px-2 py-1 text-sm text-text outline-none focus:border-accent"
          value={rowsPerPage}
          onChange={(event) =>
            onRowsPerPageChange(Number.parseInt(event.target.value, 10))
          }
        >
          {normalizedOptions.map((option) => (
            <option key={option} value={option}>
              {option}
            </option>
          ))}
        </select>

        <label htmlFor="customRowsPerPage" className="sr-only">
          Custom rows per page
        </label>
        <input
          id="customRowsPerPage"
          type="number"
          min={1}
          value={customRowsPerPage}
          onChange={(event) => setCustomRowsPerPage(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter") event.currentTarget.blur();
          }}
          onBlur={() => {
            const next = Number(customRowsPerPage);
            if (Number.isSafeInteger(next) && next > 0) {
              onRowsPerPageChange(next);
            } else {
              setCustomRowsPerPage(String(rowsPerPage));
            }
          }}
          className="w-20 rounded-md border border-border bg-surface px-2 py-1 text-sm text-text outline-none focus:border-accent"
        />

        <button
          type="button"
          className="rounded-md border border-border bg-surface px-3 py-1.5 text-sm text-text transition hover:bg-surface-muted disabled:cursor-not-allowed disabled:opacity-50"
          onClick={onPreviousPage}
          disabled={page === 0}
        >
          Previous
        </button>

        <span>Page {page + 1}</span>

        <button
          type="button"
          className="rounded-md border border-border bg-surface px-3 py-1.5 text-sm text-text transition hover:bg-surface-muted disabled:cursor-not-allowed disabled:opacity-50"
          onClick={onNextPage}
          disabled={!hasNextPage}
        >
          Next
        </button>
      </div>
    </div>
  );
}
