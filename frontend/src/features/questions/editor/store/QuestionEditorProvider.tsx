import { type ReactNode, useState } from "react";

import { QuestionEditorContext } from "./context";
import {
  createQuestionEditorStore,
  QUESTION_EDITOR_PERSIST_KEY,
} from "./store";

type QuestionEditorProviderProps = {
  children: ReactNode;
  persistKey?: string;
};

export function QuestionEditorProvider({
  children,
  persistKey = QUESTION_EDITOR_PERSIST_KEY,
}: QuestionEditorProviderProps) {
  const [store] = useState(() => createQuestionEditorStore({ persistKey }));
  return (
    <QuestionEditorContext.Provider value={store}>
      {children}
    </QuestionEditorContext.Provider>
  );
}
