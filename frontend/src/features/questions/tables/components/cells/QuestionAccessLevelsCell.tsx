import type { SharedByMeQuestionTableRow } from "../../api";

export function QuestionAccessLevelsCell({
  row,
}: {
  row: SharedByMeQuestionTableRow;
}) {
  return <span>{row.access_levels.join(", ") || "-"}</span>;
}
