import type { PublishedQuestionRow } from "../../api";

export function QuestionInstitutionCell({
  row,
}: {
  row: PublishedQuestionRow;
}) {
  return <span>{row.institution || "-"}</span>;
}
