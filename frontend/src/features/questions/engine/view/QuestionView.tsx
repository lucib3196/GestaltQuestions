import { useQuestionInstance } from "../instance";
import QuestionRenderShell from "./layout/QuestionRenderShell";

/** Present an existing instance without selecting a transport or starting a request. */
export default function QuestionView({
  solutionInDialog = false,
}: {
  solutionInDialog?: boolean;
}) {
  const status = useQuestionInstance((s) => s.status);
  const error = useQuestionInstance((s) => s.executionError);
  const instance = useQuestionInstance((s) => s.runtime?.instance);
  const requestRun = useQuestionInstance((s) => s.requestRun);
  if (status === "error") {
    return (
      <div
        className="w-full rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-800"
        role="alert"
      >
        <div className="font-semibold">Code execution failed</div>
        <pre className="mt-2 whitespace-pre-wrap font-mono text-xs">
          {error}
        </pre>
        <button type="button" onClick={requestRun}>
          Retry
        </button>
      </div>
    );
  }

  if (status === "loading" || !instance) {
    return (
      <div
        className="flex min-h-130 w-full items-center justify-center rounded-md border border-border bg-surface-strong text-sm font-medium text-text-muted"
        role="status"
        aria-live="polite"
      >
        Loading question...
      </div>
    );
  }

  return (
    <QuestionRenderShell key={instance} solutionInDialog={solutionInDialog} />
  );
}
