import { createContext, useContext } from "react";
import { type StoreApi, useStore } from "zustand";

import type { AnyResourceSchema } from "../../../stores/resourceAccess";
import type { QuestionEditorAccessSchema } from "../access/types";
import type { QuestionEditorStore } from "./types";
export type AnyQuestionEditorStoreAPI = StoreApi<QuestionEditorStore>;
export const QuestionEditorContext =
  createContext<AnyQuestionEditorStoreAPI | null>(null);

type Selector<Schema extends AnyResourceSchema, T> = (
  // eslint-disable-next-line no-unused-vars
  state: QuestionEditorStore<Schema>,
) => T;

export function useQuestionEditorStoreContext<
  Schema extends AnyResourceSchema = AnyResourceSchema,
  T = unknown,
>(selector: Selector<Schema, T>): T {
  const store = useContext(QuestionEditorContext);

  if (!store) {
    throw new Error(
      "useQuestionEditorStoreContext must be used inside QuestionEditorProvider",
    );
  }

  return useStore(
    store as unknown as StoreApi<QuestionEditorStore<Schema>>,
    selector,
  );
}

export function useQuestionEditorContext<T>(
  selector: Selector<QuestionEditorAccessSchema, T>,
): T {
  return useQuestionEditorStoreContext<QuestionEditorAccessSchema, T>(selector);
}
