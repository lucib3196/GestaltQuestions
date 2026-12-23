import api, { authHeaders } from "../../../shared/api/client";
import type {
  AddQuestionToCollectionPayload,
  CreateCollectionPayload,
  QuestionCollectionLink,
  QuestionCollectionRead,
  QuestionId,
  SearchCollectionsParams,
  UpdateCollectionPayload,
} from "./types";

/** Manage workspace collections and browse published collections. */
export default class CollectionsApi {
  private static readonly base = "/collections";

  /** Create a collection. */
  static async createCollection(
    token: string,
    payload: CreateCollectionPayload,
  ): Promise<QuestionCollectionRead> {
    const response = await api.post<QuestionCollectionRead>(
      `${this.base}/`,
      payload,
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Search owned collections. */
  static async getCollections(
    token: string,
    params: SearchCollectionsParams = {},
  ): Promise<QuestionCollectionRead[]> {
    const response = await api.get<QuestionCollectionRead[]>(`${this.base}/`, {
      params,
      headers: authHeaders(token),
    });
    return response.data;
  }

  /** Load an accessible collection. */
  static async getCollection(
    token: string,
    collectionId: string,
  ): Promise<QuestionCollectionRead> {
    const response = await api.get<QuestionCollectionRead>(
      `${this.base}/${encodeURIComponent(collectionId)}`,
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Find public collections without signing in. */
  static async searchPublishedCollections(
    params: SearchCollectionsParams = {},
  ): Promise<QuestionCollectionRead[]> {
    const { data } = await api.get<QuestionCollectionRead[]>(
      "/public/collections/search",
      { params },
    );
    return data;
  }

  /** Load published collection metadata and question IDs. */
  static async getPublishedCollection(
    collectionId: string,
  ): Promise<QuestionCollectionRead> {
    const { data } = await api.get<QuestionCollectionRead>(
      `/public/collections/${encodeURIComponent(collectionId)}`,
    );
    return data;
  }

  /** List bookmarked collections. */
  static async getBookmarkedCollections(
    token: string,
  ): Promise<QuestionCollectionRead[]> {
    const response = await api.get<QuestionCollectionRead[]>(
      `${this.base}/bookmarks`,
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Bookmark a collection. */
  static async addCollectionBookmark(
    token: string,
    collectionId: string,
  ): Promise<boolean> {
    const response = await api.put<boolean>(
      `${this.base}/${encodeURIComponent(collectionId)}/bookmark`,
      {},
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Remove a collection bookmark. */
  static async removeCollectionBookmark(
    token: string,
    collectionId: string,
  ): Promise<boolean> {
    const response = await api.delete<boolean>(
      `${this.base}/${encodeURIComponent(collectionId)}/bookmark`,
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Update collection details or status. */
  static async updateCollection(
    token: string,
    collectionId: string,
    payload: UpdateCollectionPayload,
  ): Promise<QuestionCollectionRead> {
    const response = await api.patch<QuestionCollectionRead>(
      `${this.base}/${encodeURIComponent(collectionId)}`,
      payload,
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Delete an owned collection. */
  static async deleteCollection(
    token: string,
    collectionId: string,
  ): Promise<boolean> {
    const response = await api.delete<boolean>(
      `${this.base}/${encodeURIComponent(collectionId)}`,
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Link a question to a collection. */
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
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Remove a question link from a collection. */
  static async removeQuestionFromCollection(
    token: string,
    collectionId: string,
    questionId: QuestionId,
  ): Promise<boolean> {
    const response = await api.delete<boolean>(
      `${this.base}/${encodeURIComponent(
        collectionId,
      )}/questions/${encodeURIComponent(questionId)}`,
      { headers: authHeaders(token) },
    );
    return response.data;
  }
}
