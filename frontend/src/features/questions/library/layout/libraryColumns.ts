import type { AnyTableSchema, TableColumn } from "../../../../shared/table";
import type { QuestionLibraryTableView } from "../types";

const base = ["select", "title", "status"];
const defaults: Record<QuestionLibraryTableView, string[]> = {
  myQuestions: [...base, "topics", "question_type"],
  bookmarks: [...base, "topics", "question_type"],
  sharedByMe: [...base, "access_levels", "granted_to_emails"],
  sharedWithMe: [...base, "access_levels", "access"],
};

export function libraryColumns<S extends AnyTableSchema>(
  columns: TableColumn<S>[],
  view: QuestionLibraryTableView,
): TableColumn<S>[] {
  return columns.map((column) => ({
    ...column,
    defaultVisible: defaults[view].includes(String(column.key)),
  }));
}

const widths: Record<string, number> = {
  select: 52,
  status: 120,
  access_levels: 152,
  access: 272,
  granted_to_emails: 272,
  topics: 208,
  question_type: 176,
};

export function columnWidth(key: string) {
  return widths[key] ?? 160;
}
