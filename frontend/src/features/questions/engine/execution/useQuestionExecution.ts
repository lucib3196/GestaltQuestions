import { useEffect } from "react";

import { useQuestionInstance } from "../instance";
import type { QuestionSource } from "./types";
import { useRuntimeOptions } from "./useRuntimeOptions";

/** Run once per session, explicit language change, or requested variant. */
export function useQuestionExecution(
  source: QuestionSource,
  adaptive = true,
  sourceRevision = 0,
) {
  const revision = useQuestionInstance((s) => s.runRevision);
  const { language, ...options } = useRuntimeOptions(
    source,
    adaptive,
    sourceRevision,
    revision,
  );
  const startRun = useQuestionInstance((s) => s.startRun);
  const commitRun = useQuestionInstance((s) => s.commitRun);
  const failRun = useQuestionInstance((s) => s.failRun);

  useEffect(() => {
    const controller = new globalThis.AbortController();
    const { signal } = controller;
    startRun();
    async function execute() {
      try {
        await Promise.resolve();
        if (signal.aborted) return;
        const bundle = await source.run(language, signal);
        if (!signal.aborted) commitRun(bundle);
      } catch (error) {
        if (!signal.aborted)
          failRun(error instanceof Error ? error.message : String(error));
      }
    }
    void execute();
    return () => controller.abort();
  }, [
    source,
    language,
    sourceRevision,
    revision,
    startRun,
    commitRun,
    failRun,
  ]);

  return options;
}
