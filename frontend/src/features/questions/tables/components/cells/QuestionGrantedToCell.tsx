import type { SharedQuestionTableRow } from "../../api";

export function QuestionGrantedToCell({
  row,
}: {
  row: SharedQuestionTableRow;
}) {
  return <span>{row.granted_to_emails[0] || "-"}</span>;
}
