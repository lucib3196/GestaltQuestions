import type { Dispatch } from "react";

import type {
  AnyResourceSchema,
  ResourceAccessStore,
} from "../../../stores/resourceAccess";
import type { FilePayload } from "../../../types/fileTypes";

export type QuestionEditorPane = "livePreview" | "editor";
export type QuestionEditorLayoutMode = "single" | "split";

export type QuestionEditorSessionState = {
  sourceRevision: number;
  activeFilename: string | null;
  drafts: ReadonlyMap<string, string>;
};

export type QuestionEditorSessionActions = {
  refreshSource: () => void;
  selectFile: Dispatch<string | null>;
  editFile: Dispatch<FilePayload>;
  discardDraft: Dispatch<string>;
  reconcileDrafts: Dispatch<FilePayload[]>;
};

export type QuestionEditorSettingsState = {
  layoutMode: QuestionEditorLayoutMode;
  activePanes: QuestionEditorPane[];
  splitPaneOrder: QuestionEditorPane[];
};

export type QuestionEditorSettingsActions = {
  setLayoutMode: Dispatch<QuestionEditorLayoutMode>;
  setActivePanes: Dispatch<QuestionEditorPane[]>;
  setSplitPaneOrder: Dispatch<QuestionEditorPane[]>;
  togglePane: Dispatch<QuestionEditorPane>;
  showSinglePane: Dispatch<QuestionEditorPane>;
};

export type QuestionEditorSettingsStore = QuestionEditorSettingsState &
  QuestionEditorSettingsActions;

export type QuestionEditorSessionStore = QuestionEditorSessionState &
  QuestionEditorSessionActions;
export type QuestionEditorStore<
  Schema extends AnyResourceSchema = AnyResourceSchema,
> = QuestionEditorSettingsStore &
  ResourceAccessStore<Schema> &
  QuestionEditorSessionStore;
