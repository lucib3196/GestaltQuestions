import { createStore } from "zustand";
import { persist } from "zustand/middleware";

import { createQuestionEditorSettingsSlice } from "./layoutSlice";
import { createQuestionEditorSessionSlice } from "./sessionSlice";
import type { QuestionEditorStore } from "./types";

export const QUESTION_EDITOR_PERSIST_KEY = "question-editor-settings:v1";

export function createQuestionEditorStore(
  options: { persistKey?: string } = {},
) {
  return createStore<QuestionEditorStore>()(
    persist(
      (...args) => ({
        ...createQuestionEditorSettingsSlice<QuestionEditorStore>()(...args),
        ...createQuestionEditorSessionSlice<QuestionEditorStore>()(...args),
      }),
      {
        name: options.persistKey ?? QUESTION_EDITOR_PERSIST_KEY,
        partialize: (state) => ({
          layoutMode: state.layoutMode,
          activePanes: state.activePanes,
          splitPaneOrder: state.splitPaneOrder,
        }),
      },
    ),
  );
}
