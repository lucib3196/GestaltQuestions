import type { QuestionTableRowBase } from "../../api";

export function QuestionTopicsCell({ row }: { row: QuestionTableRowBase }) {
  return <span>{row.topics?.length ? row.topics.join(", ") : "-"}</span>;
}
