import api, { authHeaders } from "../../../../shared/api/client";
import type {
  CollectionQuestionSearch,
  OwnedQuestionSearch,
  PublishedQuestionRow,
  PublishedQuestionSearch,
  QuestionTableRowBase,
  QuestionTableSearchParams,
  SharedByMeQuestionTableRow,
  SharedQuestionTableRow,
} from "./types";

/** Search reader-visible rows on the server, including inherited access. */
async function search<Row>(
  path: string,
  token: string,
  params: QuestionTableSearchParams,
) {
  const { data } = await api.post<Row[]>(path, params, {
    headers: authHeaders(token),
  });
  return data;
}

/** Fetch question lists and manage account bookmarks. */
export default class QuestionTablesApi {
  /** Search published metadata without authentication. */
  static async searchPublishedQuestions(params: PublishedQuestionSearch = {}) {
    if (params.question_ids?.length === 0) return [];
    const { data } = await api.post<PublishedQuestionRow[]>(
      "/public/questions/search",
      params,
    );
    return data;
  }

  /** Limit results to questions owned by the author. */
  static searchOwnedQuestions(token: string, params: OwnedQuestionSearch = {}) {
    return search<QuestionTableRowBase>(
      "/questions/tables/search",
      token,
      params,
    );
  }

  /** Search visible questions within one collection. */
  static searchCollectionQuestions(
    token: string,
    params: CollectionQuestionSearch,
  ) {
    return search<QuestionTableRowBase>(
      "/questions/tables/collections/search",
      token,
      params,
    );
  }

  /** Find questions that can be added to a collection. */
  static searchAccessibleQuestions(
    token: string,
    params: QuestionTableSearchParams = {},
  ) {
    return search<QuestionTableRowBase>(
      "/questions/tables/accessible/search",
      token,
      params,
    );
  }

  /** Return visible bookmarks in bookmark order. */
  static searchBookmarkedQuestions(
    token: string,
    params: QuestionTableSearchParams = {},
  ) {
    return search<QuestionTableRowBase>(
      "/questions/tables/bookmarked/search",
      token,
      params,
    );
  }

  /** List questions shared individually or through collections. */
  static async searchSharedWithMe(
    token: string,
    params: QuestionTableSearchParams = {},
  ) {
    const rows = await search<SharedQuestionTableRow>(
      "/questions/tables/shared-with-me/search",
      token,
      params,
    );
    if (rows.some((row) => !row.access)) {
      throw new Error("Couldn’t load your question roles. Try again later.");
    }
    return rows;
  }

  /** List outgoing direct grants. */
  static searchSharedByMe(
    token: string,
    params: QuestionTableSearchParams = {},
  ) {
    return search<SharedByMeQuestionTableRow>(
      "/questions/tables/shared-by-me/search",
      token,
      params,
    );
  }

  /** Load IDs for bookmark indicators. */
  static async getBookmarkedQuestionIds(token: string): Promise<string[]> {
    const response = await api.get<string[]>("/questions/bookmarks", {
      headers: authHeaders(token),
    });
    return response.data;
  }

  /** Bookmark a visible question. */
  static async addQuestionBookmark(
    token: string,
    questionId: string,
  ): Promise<boolean> {
    const response = await api.put<boolean>(
      `/questions/${encodeURIComponent(questionId)}/bookmark`,
      {},
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Remove a question bookmark. */
  static async removeQuestionBookmark(
    token: string,
    questionId: string,
  ): Promise<boolean> {
    const response = await api.delete<boolean>(
      `/questions/${encodeURIComponent(questionId)}/bookmark`,
      { headers: authHeaders(token) },
    );
    return response.data;
  }
}
