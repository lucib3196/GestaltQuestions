import { useMemo } from "react";

import { useAuth } from "../../../services/Auth";
import QuestionRuntimeApi from "../../../services/QuestionRuntime/api";
import type { QuestionSource } from "../../QuestionEngine/execution/types";
import { useQuestionExecution } from "../../QuestionEngine/execution/useQuestionExecution";
import { useQuestionEditorContext } from "../store/context";

/** Stay mounted inside the access gate, even when the preview is hidden. */
export function useEditorQuestionController(qid: string, adaptive = true) {
  const sourceRevision = useQuestionEditorContext((s) => s.sourceRevision);
  const { user } = useAuth();
  const source = useMemo<QuestionSource>(() => {
    async function getToken(signal: globalThis.AbortSignal) {
      if (!user) throw new Error("Sign in to preview this question.");
      const token = await user.getIdToken();
      signal.throwIfAborted();
      return token;
    }

    return {
      list: async (signal) =>
        QuestionRuntimeApi.listRuntimes(
          await getToken(signal),
          qid,
          false,
          signal,
        ),
      run: async (language, signal) =>
        QuestionRuntimeApi.runQuestion(
          await getToken(signal),
          qid,
          language,
          signal,
        ),
    };
  }, [qid, user]);
  return useQuestionExecution(source, adaptive, sourceRevision);
}
