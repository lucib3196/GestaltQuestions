import type { SharedByMeQuestionTableRow } from "../../api";

export function QuestionGrantedToEmailsCell({
  row,
}: {
  row: SharedByMeQuestionTableRow;
}) {
  return <span>{row.granted_to_emails.filter(Boolean).join(", ") || "-"}</span>;
}
