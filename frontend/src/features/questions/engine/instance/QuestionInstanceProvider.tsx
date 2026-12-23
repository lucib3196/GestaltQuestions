import { type ReactNode, useState } from "react";

import { QuestionInstanceContext } from "./context";
import {
  createQuestionInstanceStore,
  type QuestionInstanceState,
} from "./stores";

/** Create one isolated store for the lifetime of a keyed question session. */
export function QuestionInstanceProvider({
  children,
  initialState,
}: {
  children: ReactNode;
  initialState?: Partial<QuestionInstanceState>;
}) {
  const [store] = useState(() => createQuestionInstanceStore(initialState));
  return (
    <QuestionInstanceContext.Provider value={store}>
      {children}
    </QuestionInstanceContext.Provider>
  );
}
