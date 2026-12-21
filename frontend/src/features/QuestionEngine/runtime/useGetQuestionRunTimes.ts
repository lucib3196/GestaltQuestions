import { useEffect, useMemo, useState } from "react";

import { useAuth } from "../../../context/AuthContext";
import QuestionRuntimeApi from "../../../services/QuestionRuntime/api";
import type { QuestionRuntimeResponse } from "../../../services/QuestionRuntime/types";

type RuntimeListState = {
  qid: string;
  uid: string;
  runtimes: QuestionRuntimeResponse[];
  loading: boolean;
  error: Error | null;
};

const EMPTY_RUNTIMES: QuestionRuntimeResponse[] = [];

/** Load enabled configurations for the current authenticated question. */
export function useGetQuestionRunTimes(qid: string) {
  const { user, loading: authLoading } = useAuth();
  const [state, setState] = useState<RuntimeListState | null>(null);
  const current = state?.qid === qid && state?.uid === user?.uid ? state : null;

  useEffect(() => {
    if (authLoading || !user || !qid) return;
    let cancelled = false;
    const requestUser = user;
    const controller = new globalThis.AbortController();
    const uid = user.uid;
    setState({ qid, uid, runtimes: [], loading: true, error: null });

    async function load() {
      try {
        const token = await requestUser.getIdToken();
        if (cancelled) return;
        const runtimes = await QuestionRuntimeApi.listRuntimes(
          token,
          qid,
          false,
          controller.signal,
        );
        if (!cancelled) {
          setState({ qid, uid, runtimes, loading: false, error: null });
        }
      } catch (error) {
        if (!cancelled) {
          setState({
            qid,
            uid,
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
  }, [authLoading, qid, user]);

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
  const error = authLoading
    ? null
    : !user && qid
      ? "Sign in to load question runtimes."
      : (current?.error?.message ?? null);

  return {
    runtimes,
    runtimeLanguages,
    defaultRuntimeLanguage,
    loading:
      authLoading || Boolean(user && qid && (!current || current.loading)),
    error,
    runtimeError: current?.error ?? null,
  };
}
