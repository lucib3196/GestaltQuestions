import { createContext, useContext } from "react";
import { useStore } from "zustand";

import type { createUserLookupStore, UserLookupStore } from "./store";

type UserLookupStoreApi = ReturnType<typeof createUserLookupStore>;
export const UserLookupStoreContext = createContext<UserLookupStoreApi | null>(
  null,
);

export function useUserLookupStore<T>(selector: (state: UserLookupStore) => T) {
  const store = useContext(UserLookupStoreContext);

  if (!store) {
    throw new Error(
      "useUserLookupStore must be used within UserLookupProvider",
    );
  }

  return useStore(store, selector);
}
