import { createContext, useContext } from "react";
import { type StoreApi, useStore } from "zustand";

import type { QuestionInstanceStore } from "./stores";

export const QuestionInstanceContext =
  createContext<StoreApi<QuestionInstanceStore> | null>(null);

export function useQuestionInstance<T>(
  selector: (state: QuestionInstanceStore) => T,
): T {
  const store = useContext(QuestionInstanceContext);
  if (!store)
    throw new Error(
      "useQuestionInstance must be used within QuestionInstanceProvider",
    );
  return useStore(store, selector);
}
