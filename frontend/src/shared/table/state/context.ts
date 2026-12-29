import { createContext, useContext } from "react";
import { type StoreApi, useStore } from "zustand";

import type { AnyTableSchema } from "../types";
import type { TableStore } from "./types";

export type AnyTableStoreApi = StoreApi<TableStore<AnyTableSchema>>;
export const TableBaseContext = createContext<AnyTableStoreApi | null>(null);

export function useTableBaseContext<
  Schema extends AnyTableSchema = AnyTableSchema,
  T = unknown,
>(selector: (state: TableStore<Schema>) => T): T {
  const store = useContext(TableBaseContext);

  if (!store) {
    throw new Error(
      "useTableBaseContext must be used inside TableBaseProvider",
    );
  }

  return useStore(store as unknown as StoreApi<TableStore<Schema>>, selector);
}
