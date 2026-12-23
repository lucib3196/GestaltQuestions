import { createContext, useContext } from "react";
import { type StoreApi, useStore } from "zustand";

import type { QuestionEditorStore } from "./types";

export const QuestionEditorContext =
  createContext<StoreApi<QuestionEditorStore> | null>(null);

export function useQuestionEditorContext<T>(
  selector: (state: QuestionEditorStore) => T,
): T {
  const store = useContext(QuestionEditorContext);
  if (!store) throw new Error("Missing QuestionEditorProvider");
  return useStore(store, selector);
}
