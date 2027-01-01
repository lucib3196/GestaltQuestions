import { type ReactNode, useState, useSyncExternalStore } from "react";

import {
  getVisibleColumns,
  TableBody,
  useTableBaseContext,
} from "../../../../shared/table";
import type { TableResults } from "../../../../shared/table/base/TableBaseView";
import { useVisibleRowSelection } from "../../../../shared/table/state/selection";
import type { QuestionTableBaseSchema } from "../../tables/columnConfig";
import { LibraryToolbar } from "../toolbar/LibraryToolbar";
import type { QuestionLibraryTableView } from "../types";
import { CompactQuestionRow } from "./CompactQuestionRow";
import { columnWidth, libraryColumns } from "./libraryColumns";
import { LibraryFooter } from "./LibraryFooter";

const messages = {
  myQuestions: "No questions yet. Use New question to create your first one.",
  sharedByMe: "You haven’t shared any questions directly.",
  sharedWithMe: "No questions have been shared with you yet.",
  bookmarks: "No bookmarked questions yet.",
};

const narrowScreen = "(width < 56rem)";
function subscribeToWidth(listener: () => void) {
  const query = window.matchMedia?.(narrowScreen);
  query?.addEventListener("change", listener);
  return () => query?.removeEventListener("change", listener);
}

type Props<S extends QuestionTableBaseSchema> = TableResults<S> & {
  view: QuestionLibraryTableView;
  children: ReactNode;
};

export function LibraryResults<S extends QuestionTableBaseSchema>({
  columnDefs,
  data,
  loading,
  error,
  hasNextPage,
  getRowId,
  onRowSelect,
  view,
  children,
}: Props<S>) {
  const narrow = useSyncExternalStore(
    subscribeToWidth,
    () => window.matchMedia?.(narrowScreen).matches ?? false,
  );
  const [wideTable, setWideTable] = useState(false);
  const compact = narrow && !wideTable;
  const selection = useVisibleRowSelection(data, getRowId);
  const setSelectedIds = useTableBaseContext((s) => s.setSelectedIds);
  const visibility = useTableBaseContext((s) => s.columnVisibility);
  const search = useTableBaseContext((s) => s.search);
  const filters = useTableBaseContext((s) => s.columnFilters);
  const page = useTableBaseContext((s) => s.page);
  const clearSearch = useTableBaseContext((s) => s.setSearch);
  const retry = useTableBaseContext((s) => s.refreshRows);
  const columns = libraryColumns(columnDefs, view);
  const visible = getVisibleColumns(columns, visibility);
  const active = columns.filter(
    (c) => c.filter && Object.hasOwn(filters, String(c.key)),
  );
  const minWidth = visible.reduce(
    (sum, c) => sum + (c.key === "title" ? 288 : columnWidth(String(c.key))),
    0,
  );

  const selectPage = (
    <input
      type="checkbox"
      className="size-4 accent-accent"
      aria-label="Select visible rows"
      checked={selection.allVisibleSelected}
      ref={(el) => {
        if (el)
          el.indeterminate =
            selection.someVisibleSelected && !selection.allVisibleSelected;
      }}
      onChange={selection.toggleVisibleRows}
    />
  );

  function results() {
    if (loading)
      return (
        <p role="status" className="py-10 text-center text-text-muted">
          Loading questions…
        </p>
      );
    if (error)
      return (
        <div
          role="alert"
          className="rounded-md border border-warning-border bg-warning-muted p-4 wrap-anywhere"
        >
          {error}{" "}
          <button
            type="button"
            onClick={retry}
            className="text-accent underline"
          >
            Retry
          </button>
        </div>
      );
    if (!data.length) {
      const filtered = search.trim() || active.length;
      return (
        <p
          role="status"
          className="rounded-lg border border-dashed border-border-strong px-4 py-12 text-center text-text-muted"
        >
          {page > 0
            ? "No questions on this page."
            : filtered
              ? "No matching questions."
              : messages[view]}
          {page === 0 && search.trim() && (
            <button
              type="button"
              className="ml-2 text-accent underline"
              onClick={() => clearSearch("")}
            >
              Clear search
            </button>
          )}
        </p>
      );
    }
    if (compact)
      return (
        <div>
          <label className="inline-flex min-h-11 items-center gap-3 px-3 text-sm text-text-muted">
            {selectPage} Select visible rows
          </label>
          <ul className="divide-y divide-border-strong border-y border-border-strong">
            {data.map((row) => (
              <CompactQuestionRow<S>
                key={getRowId(row)}
                row={row}
                columns={visible}
                onOpen={() => onRowSelect?.(getRowId(row), row)}
                bookmarksView={view === "bookmarks"}
              />
            ))}
          </ul>
        </div>
      );
    if (!visible.length)
      return <p role="status">Choose a column in Columns to show results.</p>;
    return (
      <div
        role="region"
        aria-label="Question results"
        tabIndex={0}
        className="min-w-0 max-w-full overflow-x-auto rounded-md border border-border-strong bg-surface focus-visible:outline-2 focus-visible:outline-accent"
      >
        <table
          aria-label="question-table"
          style={{ minWidth }}
          className="w-full table-fixed border-collapse text-left wrap-anywhere [&_td_button]:text-left [&_button:focus-visible]:outline-accent"
        >
          <colgroup>
            {visible.map((c) => (
              <col
                key={String(c.key)}
                style={{
                  width:
                    c.key === "title" ? undefined : columnWidth(String(c.key)),
                }}
              />
            ))}
          </colgroup>
          <thead>
            <tr className="border-b border-border-strong bg-surface-secondary">
              {visible.map((c) => (
                <th
                  scope="col"
                  key={String(c.key)}
                  className="px-4 py-3 text-sm font-semibold"
                >
                  {c.key === "select" ? selectPage : c.label}
                </th>
              ))}
            </tr>
          </thead>
          <TableBody<S>
            rows={data}
            columns={visible}
            getRowId={getRowId}
            selectedIds={selection.selectedIds}
            setSelectedIds={setSelectedIds}
            onRowSelect={onRowSelect}
            className="[&_tr:has(input:checked)]:bg-accent/10"
          />
        </table>
      </div>
    );
  }

  return (
    <div className="flex min-w-0 flex-col gap-4">
      <LibraryToolbar
        columns={columns}
        active={active}
        narrow={narrow}
        wideTable={wideTable}
        setWideTable={setWideTable}
      />
      {children}
      {results()}
      {!loading && !error && (page > 0 || data.length > 0) && (
        <LibraryFooter count={data.length} hasNextPage={hasNextPage} />
      )}
    </div>
  );
}
