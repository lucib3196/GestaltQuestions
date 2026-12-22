import { QuestionView } from "../../QuestionEngine";

/** Display the editor session's most recent execution. */
export function QuestionPreviewPane() {
  return (
    <section className="flex min-w-0 flex-col gap-3 **:data-question-prompt:min-h-0 **:data-question-prompt:min-w-0 **:data-question-prompt:justify-start">
      <header className="border-b border-border pb-3">
        <h2 className="text-sm font-semibold text-text">Student preview</h2>
        <p className="mt-1 text-xs text-text-muted">
          Preview uses saved question files.
        </p>
      </header>
      <QuestionView solutionInDialog />
    </section>
  );
}
