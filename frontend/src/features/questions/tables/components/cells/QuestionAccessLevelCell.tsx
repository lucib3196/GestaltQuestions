import type { SharedQuestionTableRow } from "../../api";

export function QuestionAccessLevelCell({
  row,
}: {
  row: SharedQuestionTableRow;
}) {
  return <span>{row.access_levels?.at(0) || "-"}</span>;
}
