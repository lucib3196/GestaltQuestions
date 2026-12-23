import { useCallback } from "react";

import { useTableRowsRequest } from "../../../../shared/table/hooks/useTableRowRequest";
import { type PublishedQuestionSearch, QuestionTablesApi } from "../api";

export function usePublishedQuestionsTableRows(
  params?: PublishedQuestionSearch,
  refreshKey?: number,
) {
  const request = useCallback(
    () => QuestionTablesApi.searchPublishedQuestions(params),
    [params],
  );

  return useTableRowsRequest({
    refreshKey,
    request,
  });
}
