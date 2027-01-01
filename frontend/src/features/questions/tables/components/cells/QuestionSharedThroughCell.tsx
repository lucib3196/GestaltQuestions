import { ChevronRight } from "lucide-react";

import { accessLabels } from "../../../../access/components/accessLevels";
import type { SharedQuestionTableRow } from "../../api";

export function QuestionSharedThroughCell({
  row,
}: {
  row: SharedQuestionTableRow;
}) {
  const { direct, effective, source, paths } = row.access;
  const winners = paths.filter((path) => path.level === effective);
  const showCount = source === "collection" && winners.length > 1;
  const summary =
    source === "direct"
      ? "This question"
      : showCount
        ? `${winners.length} collections`
        : (winners[0]?.title ?? "-");

  if (!paths.length || (!direct && paths.length === 1)) {
    return <span className="block max-w-72 wrap-anywhere">{summary}</span>;
  }

  const question = row.title ?? "Untitled question";
  const label = showCount
    ? `${summary} give you ${accessLabels[effective]} access to ${question}`
    : `${summary} — ${accessLabels[effective]} for ${question}`;

  return (
    <details className="group w-60 max-w-full">
      <summary
        className="flex cursor-pointer list-none items-center gap-1 font-medium text-accent focus-visible:outline-2 focus-visible:outline-accent"
        aria-label={label}
      >
        <ChevronRight
          aria-hidden="true"
          className="size-4 shrink-0 group-open:rotate-90"
        />
        <span className="min-w-0 wrap-anywhere">{summary}</span>
      </summary>
      <dl className="mt-2 space-y-1 text-text-muted">
        {direct && (
          <div className="flex justify-between gap-3">
            <dt>This question</dt>
            <dd className="shrink-0">{accessLabels[direct]}</dd>
          </div>
        )}
        {paths.map((path) => (
          <div key={path.id} className="flex justify-between gap-3">
            <dt className="min-w-0 wrap-anywhere">{path.title}</dt>
            <dd className="shrink-0">{accessLabels[path.level]}</dd>
          </div>
        ))}
      </dl>
    </details>
  );
}
