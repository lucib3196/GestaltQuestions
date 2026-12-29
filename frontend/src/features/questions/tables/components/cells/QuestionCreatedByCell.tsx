import type { PublishedQuestionRow } from "../../api";

export function QuestionCreatedByCell({ row }: { row: PublishedQuestionRow }) {
  return <span>{row.created_by_email || "-"}</span>;
}
