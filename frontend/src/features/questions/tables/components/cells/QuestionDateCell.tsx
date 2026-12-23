export function QuestionDateCell({ value }: { value: string | null }) {
  return <span>{value ? new Date(value).toLocaleDateString() : "-"}</span>;
}
