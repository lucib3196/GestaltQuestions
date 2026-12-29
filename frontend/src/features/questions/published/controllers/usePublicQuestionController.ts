import { useMemo } from "react";

import type { QuestionSource } from "../../engine/execution/types";
import { useQuestionExecution } from "../../engine/execution/useQuestionExecution";
import QuestionRuntimeApi from "../../runtime/api";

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
