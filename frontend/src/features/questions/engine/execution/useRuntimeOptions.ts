import { useEffect, useState } from "react";

import type {
  QuestionRuntimeLanguage,
  QuestionRuntimeResponse,
} from "../../runtime/types";
import type { QuestionSource } from "./types";

type Options = {
  runtimes: QuestionRuntimeResponse[];
  error: string | null;
  preview?: { language: QuestionRuntimeLanguage; revision: number };
};

/** Discovery is independent of execution. Omit the override until explicitly selected. */
export function useRuntimeOptions(
  source: QuestionSource,
  adaptive: boolean,
  sourceRevision: number,
  revision: number,
) {
  const [options, setOptions] = useState<Options | null>(null);
  const [selected, selectLanguage] = useState<QuestionRuntimeLanguage | null>(
    null,
  );

  function updateOptions(
    records: QuestionRuntimeResponse[],
    preview?: Options["preview"],
  ) {
    const enabled = records.filter((runtime) => runtime.enabled);
    setOptions({ runtimes: enabled, error: null, preview });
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
        updateOptions(runtimes);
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
  // A default-only save does not rerun the variant already on screen.
  const preview = options?.preview;
  const activeLanguage =
    language ??
    (preview?.revision === revision ? preview.language : defaultLanguage);
  const activeRuntime =
    runtimes.find((runtime) => runtime.language === activeLanguage) ?? null;
  return {
    language,
    runtimes,
    applyRuntimes(records: QuestionRuntimeResponse[], preservePreview = false) {
      updateOptions(
        records,
        preservePreview && activeRuntime
          ? { language: activeRuntime.language, revision }
          : undefined,
      );
    },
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
