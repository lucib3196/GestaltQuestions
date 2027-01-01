import type { QuestionLibraryTableView } from "./types";

export const QUESTION_LIBRARY_TABLE_OPTIONS = [
  { id: "myQuestions", label: "My questions" },
  { id: "sharedByMe", label: "Shared by me" },
  { id: "sharedWithMe", label: "Shared with me" },
  { id: "bookmarks", label: "Bookmarks" },
] as const satisfies readonly {
  id: QuestionLibraryTableView;
  label: string;
}[];
