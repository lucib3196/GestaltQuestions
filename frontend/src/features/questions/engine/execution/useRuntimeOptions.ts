import { useEffect, useState } from "react";

import type {
  QuestionRuntimeLanguage,
  QuestionRuntimeResponse,
} from "../../runtime/types";
import type { QuestionSource } from "./types";

type Options = {
  runtimes: QuestionRuntimeResponse[];
  error: string | null;
};

/** Discovery is independent of execution. Omit the override until explicitly selected. */
export function useRuntimeOptions(
  source: QuestionSource,
  adaptive: boolean,
  sourceRevision: number,
) {
  const [options, setOptions] = useState<Options | null>(null);
  const [selected, selectLanguage] = useState<QuestionRuntimeLanguage | null>(
    null,
  );

  function applyRuntimes(records: QuestionRuntimeResponse[]) {
    const enabled = records.filter((runtime) => runtime.enabled);
    setOptions({ runtimes: enabled, error: null });
    selectLanguage((current) =>
      enabled.some((runtime) => runtime.language === current) ? current : null,
    );
  }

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
        applyRuntimes(runtimes);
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
  const defaultRuntime = runtimes.find((runtime) => runtime.is_default) ?? null;
  const defaultLanguage = defaultRuntime?.language ?? null;
  const activeLanguage = language ?? defaultLanguage;
  const activeRuntime =
    runtimes.find((runtime) => runtime.language === activeLanguage) ?? null;
  return {
    language,
    runtimes,
    applyRuntimes,
    activeRuntime,
    defaultRuntime,
    isUsingDefault:
      activeRuntime !== null && activeLanguage === defaultLanguage,
    toggle: {
      options: runtimes.map((runtime) => runtime.language),
      value: activeLanguage,
      defaultLanguage,
      onChange: selectLanguage,
    },
    loadingRuntimes: adaptive && !options,
    runtimeListError: adaptive ? options?.error : null,
  };
}
