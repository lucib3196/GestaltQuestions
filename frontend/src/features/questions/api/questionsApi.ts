import api, { authHeaders } from "../../../shared/api/client";
import type { FilePayload } from "../../../shared/types/fileTypes";
import { downloadZip } from "../../../shared/utils/downloadUtils";
import type { QuestionCollectionMembership } from "../../collections/api/types";
import type {
  QuestionCreate,
  QuestionDeleteResponse,
  QuestionFileList,
  QuestionRead,
  QuestionUpdate,
} from "./types";
/** Manage question metadata, files, and collection membership. */
export default class QuestionsApi {
  private static readonly base = "/questions";

  /** Create a question. */
  static async createQuestion(
    token: string,
    payload: QuestionCreate,
  ): Promise<QuestionRead> {
    const response = await api.post<QuestionRead>(`${this.base}/`, payload, {
      headers: authHeaders(token),
    });
    return response.data;
  }

  /** Read the question metadata. */
  static async getQuestion(
    token: string,
    questionId: string,
  ): Promise<QuestionRead> {
    const response = await api.get<QuestionRead>(
      `${this.base}/${encodeURIComponent(questionId)}`,
      {
        headers: authHeaders(token),
      },
    );
    return response.data;
  }

  /** List owned collections containing the question. */
  static async listOwnedCollections(
    token: string,
    questionId: string,
  ): Promise<QuestionCollectionMembership[]> {
    const response = await api.get<QuestionCollectionMembership[]>(
      `${this.base}/${encodeURIComponent(questionId)}/collections`,
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Update question metadata. */
  static async updateQuestion(
    token: string,
    questionId: string,
    payload: QuestionUpdate,
  ): Promise<QuestionRead> {
    const response = await api.patch<QuestionRead>(
      `${this.base}/${encodeURIComponent(questionId)}`,
      payload,
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Delete a question. */
  static async deleteQuestion(
    token: string,
    questionId: string,
  ): Promise<QuestionDeleteResponse> {
    const response = await api.delete<QuestionDeleteResponse>(
      `${this.base}/${encodeURIComponent(questionId)}`,
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Read source files for the editor. */
  static async getQuestionFileData(
    token: string,
    questionId: string,
  ): Promise<FilePayload[]> {
    const response = await api.get<FilePayload[]>(
      `${this.base}/${encodeURIComponent(questionId)}/filedata`,
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Upload multiple question files. */
  static async uploadFiles(
    token: string,
    questionId: string,
    files: File[],
  ): Promise<QuestionFileList> {
    const formData = new FormData();
    files.forEach((file) => formData.append("files", file));

    const response = await api.post<QuestionFileList>(
      `${this.base}/${encodeURIComponent(questionId)}/files`,
      formData,
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Save a question file. */
  static async writeFile(
    token: string,
    questionId: string,
    filename: string,
    data: string,
  ): Promise<string> {
    const response = await api.put<string>(
      `${this.base}/${encodeURIComponent(questionId)}/files/${encodeURIComponent(filename)}`,
      { content: data },
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Delete a question file. */
  static async deleteFile(
    token: string,
    questionId: string,
    filename: string,
  ): Promise<void> {
    const response = await api.delete<void>(
      `${this.base}/${encodeURIComponent(questionId)}/files/${encodeURIComponent(filename)}`,
      { headers: authHeaders(token) },
    );
    return response.data;
  }

  /** Download the question as a ZIP archive. */
  static async downloadQuestion(token: string, qid: string): Promise<void> {
    const response = await api.post(`${this.base}/${qid}/download`, undefined, {
      headers: authHeaders(token),
      responseType: "blob",
    });
    downloadZip(response.data, response.headers["content-disposition"]);
  }
}
