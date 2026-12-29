import { useMemo } from "react";

import { Table, TableBody, TableContainer } from "../../primitives";
import { useTableBaseContext } from "../../state/context";
import type { AnyTableSchema, RowId, TableColumn, TableRow } from "../../types";
import { getVisibleColumns } from "../../utils/getVisibleColumns";
import { TableBaseFooter } from "../footer";
import TableBaseHeader from "../headers/TableBaseHeader";

type TableBaseDataTableProps<Schema extends AnyTableSchema = AnyTableSchema> = {
  data: TableRow<Schema>[];
  loading: boolean;
  error: string | null;
  hasNextPage: boolean;
  columnDefs: TableColumn<Schema>[];
  getRowId: (_row: TableRow<Schema>) => RowId;
  onRowSelect?: (_rowId: RowId, row: TableRow<Schema>) => void;
};

export default function TableBaseDataTable<
  Schema extends AnyTableSchema = AnyTableSchema,
>({
  data,
  loading,
  error,
  hasNextPage,
  columnDefs,
  getRowId,
  onRowSelect,
}: TableBaseDataTableProps<Schema>) {
  const columnVisibility = useTableBaseContext(
    (state) => state.columnVisibility,
  );
  const resolvedColumns = useMemo(() => {
    return getVisibleColumns(columnDefs, columnVisibility);
  }, [columnDefs, columnVisibility]);
  const selectedIds = useTableBaseContext((state) => state.selectedIds);
  const setSelectedIds = useTableBaseContext((state) => state.setSelectedIds);

  return (
    <div className="flex flex-col w-full h-full">
      <TableContainer>
        <Table aria-label="question-table">
          <TableBaseHeader
            columns={resolvedColumns}
            rows={data}
            getRowId={getRowId}
          />
          {loading || error ? (
            <tbody>
              <tr>
                <td colSpan={resolvedColumns.length}>
                  <p role={error ? "alert" : "status"}>
                    {error ?? "Loading questions..."}
                  </p>
                </td>
              </tr>
            </tbody>
          ) : (
            <TableBody
              rows={data}
              columns={resolvedColumns}
              getRowId={getRowId}
              selectedIds={selectedIds}
              setSelectedIds={setSelectedIds}
              onRowSelect={onRowSelect}
            />
          )}
        </Table>
      </TableContainer>
      {!loading && !error && (
        <TableBaseFooter count={data.length} hasNextPage={hasNextPage} />
      )}
    </div>
  );
}
