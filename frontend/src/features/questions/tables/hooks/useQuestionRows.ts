import { useCallback } from "react";

import { useTableRowsRequest } from "../../../../shared/table/hooks/useTableRowRequest";
import { useAuth } from "../../../auth";
import {
  type CollectionQuestionSearch,
  type OwnedQuestionSearch,
  QuestionTablesApi,
  type QuestionTableSearchParams,
} from "../api";

function useAuthenticatedRows<Query, Row>(
  search: (token: string, query: Query) => Promise<Row[]>,
  query: Query,
  refreshKey?: number,
) {
  const { user } = useAuth();
  const request = useCallback(async () => {
    if (!user) return [];
    return search(await user.getIdToken(), query);
  }, [user, search, query]);
  return useTableRowsRequest({ enabled: Boolean(user), refreshKey, request });
}

export function useOwnedQuestionRows(
  query: OwnedQuestionSearch,
  refreshKey?: number,
) {
  return useAuthenticatedRows(
    QuestionTablesApi.searchOwnedQuestions,
    query,
    refreshKey,
  );
}

export function useAccessibleQuestionRows(
  query: QuestionTableSearchParams,
  refreshKey?: number,
) {
  return useAuthenticatedRows(
    QuestionTablesApi.searchAccessibleQuestions,
    query,
    refreshKey,
  );
}

export function useCollectionQuestionRows(
  query: CollectionQuestionSearch,
  refreshKey?: number,
) {
  return useAuthenticatedRows(
    QuestionTablesApi.searchCollectionQuestions,
    query,
    refreshKey,
  );
}

export function useSharedWithMeQuestionTableRows(
  query: QuestionTableSearchParams,
  refreshKey?: number,
) {
  return useAuthenticatedRows(
    QuestionTablesApi.searchSharedWithMe,
    query,
    refreshKey,
  );
}

export function useSharedByMeQuestionTableRows(
  query: QuestionTableSearchParams,
  refreshKey?: number,
) {
  return useAuthenticatedRows(
    QuestionTablesApi.searchSharedByMe,
    query,
    refreshKey,
  );
}

export function useBookmarkedQuestionsTableRows(
  query: QuestionTableSearchParams,
  refreshKey?: number,
) {
  return useAuthenticatedRows(
    QuestionTablesApi.searchBookmarkedQuestions,
    query,
    refreshKey,
  );
}
