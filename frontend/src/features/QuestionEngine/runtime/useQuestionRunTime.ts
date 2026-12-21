import { useEffect, useState } from "react";

import { questionAPIURL } from "../../../config/apiConfig";
import { useAuth } from "../../../context/AuthContext";
import QuestionRuntimeApi from "../../../services/QuestionRuntime/api";
import type { QuestionRuntimeLanguage } from "../../../services/QuestionRuntime/types";
import { useQuestionInstance } from "../instance";

type ExecutionState = {
  questionID: string;
  uid: string;
  serverMode: QuestionRuntimeLanguage | null;
  refreshKey: number | undefined;
  loading: boolean;
  error: Error | null;
};

/** Execute saved files after authentication and ignore superseded results. */
export function useRunQuestion(
  questionID: string,
  serverMode: QuestionRuntimeLanguage | null,
  refreshKey?: number,
) {
  const { user, loading: authLoading } = useAuth();
  const setRunTimeContent = useQuestionInstance((s) => s.setRunTimeContent);
  const [state, setState] = useState<ExecutionState | null>(null);
  const current =
    state?.questionID === questionID &&
    state?.uid === user?.uid &&
    state?.serverMode === serverMode &&
    state?.refreshKey === refreshKey
      ? state
      : null;

  useEffect(() => {
    if (authLoading || !user || !questionID) return;
    let cancelled = false;
    const requestUser = user;
    const controller = new globalThis.AbortController();
    const request = { questionID, uid: user.uid, serverMode, refreshKey };
    setState({ ...request, loading: true, error: null });

    async function run() {
      try {
        const token = await requestUser.getIdToken();
        if (cancelled) return;
        const data = await QuestionRuntimeApi.runQuestion(
          token,
          questionID,
          serverMode,
          controller.signal,
        );
        if (!cancelled) {
          setRunTimeContent(data);
          setState({ ...request, loading: false, error: null });
        }
      } catch (error) {
        if (!cancelled) {
          setState({
            ...request,
            loading: false,
            error: error instanceof Error ? error : new Error(String(error)),
          });
        }
      }
    }

    void run();
    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [
    authLoading,
    user,
    questionID,
    serverMode,
    refreshKey,
    setRunTimeContent,
  ]);

  const error = authLoading
    ? null
    : !questionID
      ? "Missing question id."
      : !user
        ? "Sign in to execute this question."
        : (current?.error?.message ?? null);

  return {
    error,
    loading:
      authLoading ||
      Boolean(user && questionID && (!current || current.loading)),
    runtimeError: current?.error ?? null,
  };
}

export function useQuestionFigure(src: string, baseStorage?: string) {
  const [image, setImage] = useState<string>("");

  useEffect(() => {
    let cancelled = false;

    const normalizedBase = baseStorage?.replace(/\/+$/, "") ?? "";
    const normalizedSrc = src.replace(/^\/+|\/+$/g, "");

    if (!normalizedBase || !normalizedSrc) {
      setImage("");
      return;
    }

    const resolvedSrc = `${normalizedBase}/${normalizedSrc}`;
    const imageUrl = `${questionAPIURL}/images/firebase-data-url?path=${encodeURIComponent(resolvedSrc)}`;

    const load = async () => {
      try {
        const response = await fetch(imageUrl);
        if (!response.ok) {
          throw new Error(`Failed to load image: ${response.status}`);
        }

        const data = (await response.json()) as { src?: string };
        if (!cancelled) {
          setImage(data.src ?? "");
        }
      } catch {
        if (!cancelled) {
          setImage("");
        }
      }
    };

    void load();

    return () => {
      cancelled = true;
    };
  }, [src, baseStorage]);

  return { image };
}
