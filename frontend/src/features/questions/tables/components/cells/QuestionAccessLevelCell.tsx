import { accessLabels } from "../../../../access/components/accessLevels";
import type { SharedQuestionTableRow } from "../../api";

export function QuestionAccessLevelCell({
  row,
}: {
  row: SharedQuestionTableRow;
}) {
  return <span>{accessLabels[row.access.effective]}</span>;
}
