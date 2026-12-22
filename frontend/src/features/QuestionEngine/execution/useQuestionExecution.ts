import { useEffect, useState } from "react";

import type {
  QuestionRuntimeLanguage,
  QuestionRuntimeResponse,
} from "../../../services/QuestionRuntime/types";
import { useQuestionInstance } from "../instance";
import type { QuestionSource } from "./types";

type Options = {
  runtimes: QuestionRuntimeResponse[];
  error: string | null;
};

/** Discovery is independent of execution. Omit the override until explicitly selected. */
function useRuntimeOptions(
  source: QuestionSource,
  adaptive: boolean,
  sourceRevision: number,
) {
  const [options, setOptions] = useState<Options | null>(null);
  const [selected, selectLanguage] = useState<QuestionRuntimeLanguage | null>(
    null,
  );

  useEffect(() => {
    if (!adaptive) return;
    const controller = new globalThis.AbortController();
    const { signal } = controller;
    async function load() {
      try {
        // Allow cleanup of a discarded mount before starting network work.
        await Promise.resolve();
        if (signal.aborted) return;
        const runtimes = await source.list(signal);
        if (signal.aborted) return;
        const enabled = runtimes.filter((runtime) => runtime.enabled);
        setOptions({ runtimes: enabled, error: null });
        selectLanguage((current) =>
          enabled.some((runtime) => runtime.language === current)
            ? current
            : null,
        );
      } catch (error) {
        if (signal.aborted) return;
        setOptions({
          runtimes: [],
          error: error instanceof Error ? error.message : String(error),
        });
        selectLanguage(null);
      }
    }
    void load();
    return () => controller.abort();
  }, [source, adaptive, sourceRevision]);

  const runtimes = adaptive ? (options?.runtimes ?? []) : [];
  const language = adaptive ? selected : null;
  return {
    language,
    toggle: {
      options: runtimes.map((runtime) => runtime.language),
      value:
        language ??
        runtimes.find((runtime) => runtime.is_default)?.language ??
        null,
      onChange: selectLanguage,
    },
    loadingRuntimes: adaptive && !options,
    runtimeListError: adaptive ? options?.error : null,
  };
}

/** Run once per session, explicit language change, or requested variant. */
export function useQuestionExecution(
  source: QuestionSource,
  adaptive = true,
  sourceRevision = 0,
) {
  const { language, ...options } = useRuntimeOptions(
    source,
    adaptive,
    sourceRevision,
  );
  const revision = useQuestionInstance((s) => s.runRevision);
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
