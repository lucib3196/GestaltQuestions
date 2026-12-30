import { accessLabel } from "../../../../access/components/accessLevels";
import type { SharedQuestionTableRow } from "../../api";

export function QuestionAccessLevelCell({
  row,
}: {
  row: SharedQuestionTableRow;
}) {
  return <span>{accessLabel(row.access_levels?.at(0) || "-")}</span>;
}
