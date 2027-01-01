import { useMemo, useState } from "react";

import { useAuth } from "../../../auth";
import type { QuestionSource } from "../../engine/execution/types";
import { useQuestionExecution } from "../../engine/execution/useQuestionExecution";
import QuestionRuntimeApi from "../../runtime/api";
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
  const execution = useQuestionExecution(source, adaptive, sourceRevision);
  const [savingDefault, setSavingDefault] = useState(false);
  const [defaultError, setDefaultError] = useState<string | null>(null);

  async function makeDefault() {
    const runtime = execution.activeRuntime;
    if (!user || !runtime || runtime.is_default || savingDefault) return;
    setSavingDefault(true);
    setDefaultError(null);
    try {
      const token = await user.getIdToken();
      const updated = await QuestionRuntimeApi.setDefaultRuntime(
        token,
        qid,
        runtime.language,
      );
      // Keep the explicit preview selection so saving does not generate a new variant.
      execution.applyRuntimes(updated);
    } catch (error) {
      setDefaultError(
        error instanceof Error
          ? error.message
          : "Unable to save the default runtime.",
      );
    } finally {
      setSavingDefault(false);
    }
  }

  return { ...execution, savingDefault, defaultError, makeDefault };
}
