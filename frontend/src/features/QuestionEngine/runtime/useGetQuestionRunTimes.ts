import { useEffect, useMemo, useState } from "react";

import QuestionRuntimeApi from "../../../services/QuestionRuntime/api";
import type { QuestionRuntimeResponse } from "../../../services/QuestionRuntime/types";

type RuntimeListState = {
  qid: string;
  runtimes: QuestionRuntimeResponse[];
  loading: boolean;
  error: Error | null;
};

const EMPTY_RUNTIMES: QuestionRuntimeResponse[] = [];

/** Load enabled configurations for a published question. */
export function useGetQuestionRunTimes(qid: string) {
  const [state, setState] = useState<RuntimeListState | null>(null);
  const current = state?.qid === qid ? state : null;

  useEffect(() => {
    if (!qid) return;
    let cancelled = false;
    const controller = new globalThis.AbortController();
    setState({ qid, runtimes: [], loading: true, error: null });

    async function load() {
      try {
        const runtimes = await QuestionRuntimeApi.listPublicRuntimes(
          qid,
          controller.signal,
        );
        if (!cancelled) {
          setState({ qid, runtimes, loading: false, error: null });
        }
      } catch (error) {
        if (!cancelled) {
          setState({
            qid,
            runtimes: [],
            loading: false,
            error: error instanceof Error ? error : new Error(String(error)),
          });
        }
      }
    }

    void load();
    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [qid]);

  const runtimes = current?.runtimes ?? EMPTY_RUNTIMES;
  const runtimeLanguages = useMemo(
    () =>
      runtimes
        .filter((runtime) => runtime.enabled)
        .map((runtime) => runtime.language),
    [runtimes],
  );
  const defaultRuntimeLanguage =
    runtimes.find((runtime) => runtime.enabled && runtime.is_default)
      ?.language ?? null;
  const error = !qid
    ? "Missing question id."
    : (current?.error?.message ?? null);

  return {
    runtimes,
    runtimeLanguages,
    defaultRuntimeLanguage,
    loading: Boolean(qid && (!current || current.loading)),
    error,
    runtimeError: current?.error ?? null,
  };
}
