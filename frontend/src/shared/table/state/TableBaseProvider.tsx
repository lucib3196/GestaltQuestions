import { type ReactNode, useState } from "react";

import type { AnyTableSchema } from "../types";
import { type AnyTableStoreApi, TableBaseContext } from "./context";
import { createTableStore } from "./store";
import type { TableStore } from "./types";

type TableBaseProviderProps<Schema extends AnyTableSchema = AnyTableSchema> = {
  children: ReactNode;
  initialState?: Partial<TableStore<Schema>>;
  persistKey?: string;
};

export function TableBaseProvider<
  Schema extends AnyTableSchema = AnyTableSchema,
>({
  children,
  initialState,
  persistKey = "table-settings",
}: TableBaseProviderProps<Schema>) {
  const [store] = useState(() =>
    createTableStore<Schema>({ persistKey, preloaded: initialState }),
  );

  return (
    <TableBaseContext.Provider value={store as unknown as AnyTableStoreApi}>
      {children}
    </TableBaseContext.Provider>
  );
}
