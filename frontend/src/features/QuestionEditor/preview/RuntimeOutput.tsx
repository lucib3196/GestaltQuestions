import { useState } from "react";

import { useQuestionInstance } from "../../QuestionEngine/instance";

type QuestionLogsPanelProps = {
  logs?: string[];
};

const EMPTY_LOGS: string[] = [];

function QuestionLogsPanel({ logs = EMPTY_LOGS }: QuestionLogsPanelProps) {
  return (
    <section className="overflow-hidden rounded-lg border border-border bg-surface">
      <div className="flex items-center justify-between border-b border-border bg-surface-strong px-3 py-2">
        <h3 className="text-sm font-semibold text-text">Runtime output</h3>
        <span className="text-xs text-text-soft">
          {logs.length} {logs.length === 1 ? "entry" : "entries"}
        </span>
      </div>

      <div className="max-h-64 overflow-y-auto bg-code p-3 font-mono text-xs leading-5 text-text">
        {logs.length > 0 ? (
          logs.map((log, index) => (
            <div
              key={index}
              className="whitespace-pre-wrap border-b border-border py-1 last:border-b-0"
            >
              {log}
            </div>
          ))
        ) : (
          <div className="text-text-soft">No output from the latest run.</div>
        )}
      </div>
    </section>
  );
}

/** Display the latest generated runtime logs. */
export function RuntimeOutput() {
  const [showLogs, setShowLogs] = useState(false);
  const status = useQuestionInstance((s) => s.status);
  const error = useQuestionInstance((s) => s.executionError);
  const logs = useQuestionInstance((s) => s.runtime?.logs ?? EMPTY_LOGS);

  if (status === "loading") return <p role="status">Running saved question…</p>;
  if (status === "error") return <p role="alert">Execution failed. {error}</p>;
  return (
    <div className="flex flex-col gap-3">
      <button
        type="button"
        aria-expanded={showLogs}
        className="self-start rounded-md border border-border bg-button-secondary px-3 py-1.5 text-sm font-medium text-text transition-colors hover:border-border-strong hover:bg-surface-muted"
        onClick={() => setShowLogs((visible) => !visible)}
      >
        {showLogs ? "Hide runtime output" : `Runtime output (${logs.length})`}
      </button>
      {showLogs && <QuestionLogsPanel logs={logs} />}
    </div>
  );
}
