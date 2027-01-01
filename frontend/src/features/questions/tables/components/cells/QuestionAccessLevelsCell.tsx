import { accessLabel } from "../../../../access/components/accessLevels";
import type { SharedByMeQuestionTableRow } from "../../api";

export function QuestionAccessLevelsCell({
  row,
}: {
  row: SharedByMeQuestionTableRow;
}) {
  return <span>{row.access_levels.map(accessLabel).join(", ") || "-"}</span>;
}
