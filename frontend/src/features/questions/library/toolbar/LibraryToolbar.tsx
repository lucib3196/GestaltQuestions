import { Columns3, Search, SlidersHorizontal, X } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";

import {
  type AnyTableSchema,
  ColumnFilterControl,
  type TableColumn,
  useTableBaseContext,
} from "../../../../shared/table";

type Props<S extends AnyTableSchema> = {
  columns: TableColumn<S>[];
  active: TableColumn<S>[];
  narrow: boolean;
  wideTable: boolean;
  setWideTable: (value: boolean) => void;
};

const buttonClass =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-md border border-border-strong px-3 text-sm font-medium hover:bg-surface-secondary focus-visible:outline-accent aria-expanded:border-accent aria-expanded:text-accent";

export function LibraryToolbar<S extends AnyTableSchema>({
  columns,
  active,
  narrow,
  wideTable,
  setWideTable,
}: Props<S>) {
  const search = useTableBaseContext((s) => s.search);
  const setSearch = useTableBaseContext((s) => s.setSearch);
  const visibility = useTableBaseContext((s) => s.columnVisibility);
  const setVisible = useTableBaseContext((s) => s.setColumnVisibility);
  const filters = useTableBaseContext((s) => s.columnFilters);
  const clearFilter = useTableBaseContext((s) => s.clearColumnFilterValue);
  const clearFilters = useTableBaseContext((s) => s.clearColumnFilters);
  const [panel, setPanel] = useState<"columns" | "filters" | "options" | null>(
    null,
  );
  const container = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement | null>(null);
  const panelId = useId();
  useEffect(() => setPanel(null), [narrow]);
  useEffect(() => {
    if (!panel) return;
    function dismiss(event: Event) {
      if (!container.current?.contains(event.target as Node)) setPanel(null);
    }
    document.addEventListener("click", dismiss);

    return () => {
      document.removeEventListener("click", dismiss);
    };
  }, [panel]);

  function control(id: NonNullable<typeof panel>, label: string) {
    const Icon = id === "columns" ? Columns3 : SlidersHorizontal;
    return (
      <button
        type="button"
        className={buttonClass}
        aria-expanded={panel === id}
        aria-controls={panel === id ? panelId : undefined}
        onClick={(event) => {
          trigger.current = event.currentTarget;
          setPanel(panel === id ? null : id);
        }}
      >
        <Icon className="size-4" aria-hidden="true" />
        {label}
        {id !== "columns" && active.length > 0 && ` (${active.length})`}
      </button>
    );
  }

  return (
    <div
      ref={container}
      className="space-y-3"
      onKeyDown={(event) => {
        if (event.key === "Escape" && panel) {
          event.preventDefault();
          setPanel(null);
          trigger.current?.focus();
        }
      }}
    >
      <div className="flex flex-wrap items-center gap-2">
        <div className="flex min-h-11 min-w-32 flex-1 items-center gap-2 rounded-md border border-border-strong bg-surface px-3 focus-within:border-accent">
          <Search
            aria-hidden="true"
            className="size-4 shrink-0 text-text-muted"
          />
          <input
            type="text"
            aria-label="Search questions"
            placeholder="Search questions…"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            className="min-w-0 flex-1 py-2 text-sm outline-none placeholder:text-text-muted"
          />
          {search && (
            <button
              type="button"
              aria-label="Clear search"
              className="p-1 text-text-muted hover:text-accent"
              onClick={() => setSearch("")}
            >
              <X className="size-4" aria-hidden="true" />
            </button>
          )}
        </div>
        {narrow ? (
          control("options", "Options")
        ) : (
          <>
            {control("columns", "Columns")}
            {control("filters", "Filters")}
          </>
        )}
        {active.length > 0 && (
          <button type="button" className={buttonClass} onClick={clearFilters}>
            Clear filters
          </button>
        )}
      </div>
      {active.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {active.map((c) => {
            const key = String(c.key);
            const value = filters[key];
            const text =
              typeof value === "boolean"
                ? c.filter?.booleanLabels?.[value ? "true" : "false"]
                : Array.isArray(value)
                  ? value.join(", ")
                  : String(value);
            return (
              <button
                key={key}
                type="button"
                onClick={() => clearFilter(key)}
                className="inline-flex max-w-full items-center gap-2 rounded-md bg-accent/10 px-3 py-2 text-sm text-accent wrap-anywhere"
              >
                <span className="sr-only">Remove filter </span>
                {c.label} · {text}
                <X className="size-4 shrink-0" aria-hidden="true" />
              </button>
            );
          })}
        </div>
      )}
      {panel && (
        <div
          id={panelId}
          className="space-y-4 rounded-lg border border-border bg-surface p-4 text-sm"
        >
          {panel === "options" && (
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                className="accent-accent"
                checked={wideTable}
                onChange={(e) => setWideTable(e.target.checked)}
              />
              Use wide table
            </label>
          )}
          {panel !== "filters" && (
            <fieldset className="min-w-0">
              <legend className="mb-2 font-semibold">Columns</legend>
              <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,11rem),1fr))] gap-x-4">
                {columns.map((c) => {
                  const key = String(c.key);
                  if (
                    narrow &&
                    !wideTable &&
                    (key === "select" || key === "title")
                  )
                    return null;
                  return (
                    <label
                      key={key}
                      className="flex min-h-10 items-center gap-2"
                    >
                      <input
                        type="checkbox"
                        className="size-4 accent-accent"
                        checked={visibility[key] ?? c.defaultVisible ?? false}
                        onChange={(e) => setVisible(key, e.target.checked)}
                      />
                      {c.label}
                    </label>
                  );
                })}
              </div>
            </fieldset>
          )}
          {panel !== "columns" && (
            <fieldset className="min-w-0">
              <legend className="mb-2 font-semibold">Filters</legend>
              <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,14rem),1fr))] items-start gap-4">
                {columns.map(
                  (c) =>
                    c.filter &&
                    c.filter.show !== false && (
                      <fieldset
                        key={String(c.key)}
                        className="min-w-0 [&_.absolute]:static [&_.absolute]:w-full"
                      >
                        <legend className="text-text-muted">{c.label}</legend>
                        <ColumnFilterControl<S>
                          column={{
                            ...c,
                            filter: { ...c.filter, label: `Filter ${c.label}` },
                          }}
                        />
                      </fieldset>
                    ),
                )}
              </div>
            </fieldset>
          )}
          <button
            type="button"
            className={buttonClass}
            onClick={() => {
              setPanel(null);
              trigger.current?.focus();
            }}
          >
            Done
          </button>
        </div>
      )}
    </div>
  );
}
