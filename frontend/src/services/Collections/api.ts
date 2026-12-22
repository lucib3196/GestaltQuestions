import api from "../client";
import { QUESTION_TABLE_ENDPOINTS } from "../QuestionTables/api";
import type { QuestionTableRowBase } from "../QuestionTables/types";
import type {
  AddQuestionToCollectionPayload,
  CollectionQuestionSummary,
  CreateCollectionPayload,
  QuestionCollection,
  QuestionCollectionLink,
  QuestionCollectionRead,
  QuestionId,
  SearchCollectionsParams,
  UpdateCollectionPayload,
} from "./types";

export default class CollectionsApi {
  private static readonly base = "/collections";

  private static authHeaders(token: string) {
    return { Authorization: `Bearer ${token}` };
  }

  static async createCollection(
    token: string,
    payload: CreateCollectionPayload,
  ): Promise<QuestionCollection> {
    const response = await api.post<QuestionCollection>(
      `${this.base}/`,
      payload,
      { headers: this.authHeaders(token) },
    );
    return response.data;
  }

  static async getCollections(
    token: string,
    params: SearchCollectionsParams = {},
  ): Promise<QuestionCollectionRead[]> {
    const response = await api.get<QuestionCollectionRead[]>(`${this.base}/`, {
      params,
      headers: this.authHeaders(token),
    });
    return response.data;
  }

  static async getCollection(
    token: string,
    collectionId: string,
  ): Promise<QuestionCollectionRead> {
    const response = await api.get<QuestionCollectionRead>(
      `${this.base}/${encodeURIComponent(collectionId)}`,
      { headers: this.authHeaders(token) },
    );
    return response.data;
  }

  static async getCollectionQuestions(
    token: string,
    collectionId: string,
    questionCount: number,
  ): Promise<CollectionQuestionSummary[]> {
    const response = await api.post<
      Pick<QuestionTableRowBase, "question_id" | "title">[]
    >(
      QUESTION_TABLE_ENDPOINTS.developerCollectionQuestionsSearch,
      { collection_id: collectionId, limit: questionCount },
      { headers: this.authHeaders(token) },
    );
    return response.data.map(({ question_id, title }) => ({
      id: question_id,
      title,
    }));
  }

  static async searchCollections(
    token: string,
    params: SearchCollectionsParams = {},
  ): Promise<QuestionCollectionRead[]> {
    return this.getCollections(token, params);
  }

  static async searchPublishedCollections(
    token: string,
    params: SearchCollectionsParams = {},
  ): Promise<QuestionCollectionRead[]> {
    const response = await api.get<QuestionCollectionRead[]>(
      `${this.base}/public/search`,
      {
        params,
        headers: this.authHeaders(token),
      },
    );
    return response.data;
  }

  static async getBookmarkedCollections(
    token: string,
  ): Promise<QuestionCollectionRead[]> {
    const response = await api.get<QuestionCollectionRead[]>(
      `${this.base}/bookmarks`,
      { headers: this.authHeaders(token) },
    );
    return response.data;
  }

  static async addCollectionBookmark(
    token: string,
    collectionId: string,
  ): Promise<boolean> {
    const response = await api.put<boolean>(
      `${this.base}/${encodeURIComponent(collectionId)}/bookmark`,
      {},
      { headers: this.authHeaders(token) },
    );
    return response.data;
  }

  static async removeCollectionBookmark(
    token: string,
    collectionId: string,
  ): Promise<boolean> {
    const response = await api.delete<boolean>(
      `${this.base}/${encodeURIComponent(collectionId)}/bookmark`,
      { headers: this.authHeaders(token) },
    );
    return response.data;
  }

  static async updateCollection(
    token: string,
    collectionId: string,
    payload: UpdateCollectionPayload,
  ): Promise<QuestionCollection> {
    const response = await api.patch<QuestionCollection>(
      `${this.base}/${encodeURIComponent(collectionId)}`,
      payload,
      { headers: this.authHeaders(token) },
    );
    return response.data;
  }

  static async deleteCollection(
    token: string,
    collectionId: string,
  ): Promise<boolean> {
    const response = await api.delete<boolean>(
      `${this.base}/${encodeURIComponent(collectionId)}`,
      { headers: this.authHeaders(token) },
    );
    return response.data;
  }

  static async addQuestionToCollection(
    token: string,
    collectionId: string,
    questionId: QuestionId,
  ): Promise<QuestionCollectionLink> {
    const payload: AddQuestionToCollectionPayload = {
      question_id: questionId,
    };

    const response = await api.post<QuestionCollectionLink>(
      `${this.base}/${encodeURIComponent(collectionId)}/questions`,
      payload,
      { headers: this.authHeaders(token) },
    );
    return response.data;
  }

  static async removeQuestionFromCollection(
    token: string,
    collectionId: string,
    questionId: QuestionId,
  ): Promise<boolean> {
    const response = await api.delete<boolean>(
      `${this.base}/${encodeURIComponent(
        collectionId,
      )}/questions/${encodeURIComponent(questionId)}`,
      { headers: this.authHeaders(token) },
    );
    return response.data;
  }
}
