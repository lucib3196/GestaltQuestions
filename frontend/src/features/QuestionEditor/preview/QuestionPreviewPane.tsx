import type { QuestionRuntimeLanguage } from "../../../services/QuestionRuntime/types";
import QuestionRender from "../../QuestionEngine/QuestionRender";

type QuestionPreviewPaneProps = {
  qid: string;
  serverMode: QuestionRuntimeLanguage | null;
};

/** Render saved question files using the editor's shared instance. */
export function QuestionPreviewPane({
  qid,
  serverMode,
}: QuestionPreviewPaneProps) {
  return (
    <section className="flex min-w-0 flex-col gap-3 [&_[data-question-prompt]]:min-h-0 [&_[data-question-prompt]]:min-w-0 [&_[data-question-prompt]]:justify-start">
      <header className="border-b border-border pb-3">
        <h2 className="text-sm font-semibold text-text">Student preview</h2>
        <p className="mt-1 text-xs text-text-muted">
          Preview uses saved question files.
        </p>
      </header>
      <QuestionRender
        qid={qid}
        serverSettings={serverMode}
        withProvider={false}
        solutionInDialog
      />
    </section>
  );
}
