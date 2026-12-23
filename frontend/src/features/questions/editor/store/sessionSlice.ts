import type { StateCreator } from "zustand";

import type { QuestionEditorSessionStore } from "./types";

export type QuestionEditorSessionSliceCreator<
  Store extends QuestionEditorSessionStore = QuestionEditorSessionStore,
  Slice = QuestionEditorSessionStore,
> = StateCreator<Store, [], [], Slice>;

export function createQuestionEditorSessionSlice<
  Store extends QuestionEditorSessionStore = QuestionEditorSessionStore,
>(): QuestionEditorSessionSliceCreator<Store, QuestionEditorSessionStore> {
  return (set) => ({
    sourceRevision: 0,
    activeFilename: null,
    drafts: new Map<string, string>(),
    refreshSource: () =>
      set(
        (state) =>
          ({ sourceRevision: state.sourceRevision + 1 }) as Partial<Store>,
      ),
    selectFile: (activeFilename) => set({ activeFilename } as Partial<Store>),
    editFile: ({ filename, content }) =>
      set((state) => ({
        ...state,
        drafts: new Map(state.drafts).set(filename, content),
      })),
    reconcileDrafts: (saved) =>
      set((state) => {
        const drafts = new Map(state.drafts);
        for (const file of saved) {
          if (drafts.get(file.filename) === file.content)
            drafts.delete(file.filename);
        }
        return drafts.size === state.drafts.size ? state : { ...state, drafts };
      }),
    discardDraft: (filename) =>
      set((state) => {
        if (!state.drafts.has(filename)) return state;
        const drafts = new Map(state.drafts);
        drafts.delete(filename);
        return { ...state, drafts };
      }),
  });
}
