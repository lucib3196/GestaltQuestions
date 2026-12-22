import { type ReactNode, useState } from "react";

import type { AnyResourceSchema } from "../../../stores/resourceAccess";
import {
  type AnyQuestionEditorStoreAPI,
  QuestionEditorContext,
} from "./context";
import {
  createQuestionEditorStore,
  QUESTION_EDITOR_PERSIST_KEY,
} from "./store";

type QuestionEditorProviderProps = {
  children: ReactNode;
  persistKey?: string;
};

export function QuestionEditorProvider<
  Schema extends AnyResourceSchema = AnyResourceSchema,
>({
  children,
  persistKey = QUESTION_EDITOR_PERSIST_KEY,
}: QuestionEditorProviderProps) {
  const [store] = useState(() =>
    createQuestionEditorStore<Schema>({ persistKey }),
  );
  return (
    <QuestionEditorContext.Provider
      value={store as unknown as AnyQuestionEditorStoreAPI}
    >
      {children}
    </QuestionEditorContext.Provider>
  );
}
