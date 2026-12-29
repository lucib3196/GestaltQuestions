import { useTableBaseContext } from "../../state/context";
import { TableFooter as TableFooterBase } from "./TableFooter";

type TableFooterProps = {
  count: number;
  hasNextPage: boolean;
};
export function TableBaseFooter({ count, hasNextPage }: TableFooterProps) {
  const page = useTableBaseContext((s) => s.page);
  const setPage = useTableBaseContext((s) => s.setPage);
  const rowsPerPage = useTableBaseContext((s) => s.rowsPerPage);
  const setRowsPerPage = useTableBaseContext((s) => s.setRowsPerPage);
  const offset = page * rowsPerPage;

  return (
    <TableFooterBase
      from={count ? offset + 1 : 0}
      to={count ? offset + count : 0}
      hasNextPage={hasNextPage}
      page={page}
      rowsPerPage={rowsPerPage}
      onRowsPerPageChange={setRowsPerPage}
      onPreviousPage={() => setPage(Math.max(0, page - 1))}
      onNextPage={() => setPage(page + 1)}
    />
  );
}
