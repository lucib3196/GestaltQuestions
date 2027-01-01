import { type ComponentProps, type ReactNode, useEffect, useMemo } from "react";

import { TableBaseDataTable } from "../components";
import type { TableConfig } from "../config/types";
import type { TableStore } from "../state";
import { useTableBaseContext } from "../state";
import type { RowId } from "../types";
import type { AnyTableSchema, PartialQuery, TableRow } from "../types";
import { buildQuery } from "./buildQuery";

export type TableResults<Schema extends AnyTableSchema> = ComponentProps<
  typeof TableBaseDataTable<Schema>
>;

type Props<Schema extends AnyTableSchema = AnyTableSchema> = {
  config: TableConfig<Schema>;
  renderResults?: (results: TableResults<Schema>) => ReactNode;
  baseQuery?: PartialQuery<Schema>;
  onRowSelect?: (_rowId: RowId, row: TableRow<Schema>) => void;
};
export function TableBaseView<Schema extends AnyTableSchema = AnyTableSchema>({
  config,
  renderResults,
  baseQuery,
  onRowSelect,
}: Props<Schema>) {
  // Build and publish the column definitions used by this table instance.
  const columnsDef = useMemo(() => config.createColumnDefs(), [config]);
  const setColumnDefs = useTableBaseContext<
    Schema,
    TableStore<Schema>["setColumnDefs"]
  >((s) => s.setColumnDefs);

  useEffect(() => setColumnDefs(columnsDef), [columnsDef, setColumnDefs]);

  // Read the current table controls from shared state.
  const searchTerm = useTableBaseContext<Schema, string>((s) => s.search);
  const rawFilters = useTableBaseContext<
    Schema,
    TableStore<Schema>["columnFilters"]
  >((s) => s.columnFilters);
  const refreshKey = useTableBaseContext<Schema, number>((s) => s.refreshKey);

  const page = useTableBaseContext((s) => s.page);
  const rowsPerPage = useTableBaseContext((s) => s.rowsPerPage);

  // Convert table controls into the query shape expected by the row loader.
  const query = useMemo(
    () => ({
      ...buildQuery(columnsDef, rawFilters, searchTerm, baseQuery),
      offset: page * rowsPerPage,
      limit: rowsPerPage + 1,
    }),
    [columnsDef, rawFilters, searchTerm, baseQuery, page, rowsPerPage],
  );

  // Load rows for the current query, using refreshKey to force a refetch.
  const { rows, loading, error } = config.useRows(query, refreshKey);

  const results: TableResults<Schema> = {
    loading,
    error,
    data: loading || error ? [] : rows.slice(0, rowsPerPage),
    hasNextPage: rows.length > rowsPerPage,
    columnDefs: columnsDef,
    getRowId: config.getRowId,
    onRowSelect,
  };
  return renderResults ? (
    renderResults(results)
  ) : (
    <TableBaseDataTable<Schema> {...results} />
  );
}
