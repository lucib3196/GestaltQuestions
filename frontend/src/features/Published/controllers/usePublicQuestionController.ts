import { useMemo } from "react";

import QuestionRuntimeApi from "../../../services/QuestionRuntime/api";
import type { QuestionSource } from "../../QuestionEngine/execution/types";
import { useQuestionExecution } from "../../QuestionEngine/execution/useQuestionExecution";

/** Published questions always use the anonymous endpoints. */
export function usePublicQuestionController(qid: string) {
  const source = useMemo<QuestionSource>(
    () => ({
      list: (signal) => QuestionRuntimeApi.listPublicRuntimes(qid, signal),
      run: (language, signal) =>
        QuestionRuntimeApi.runPublicQuestion(qid, language, signal),
    }),
    [qid],
  );
  return useQuestionExecution(source);
}
