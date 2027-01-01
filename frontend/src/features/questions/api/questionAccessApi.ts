import api, { authHeaders } from "../../../shared/api/client";
import type {
  MyQuestionAccessRead,
  QuestionAccessRead,
  QuestionSharePreviewRead,
  QuestionSharePreviewRequest,
} from "./questionAccessTypes";

function accessPath(questionId: string) {
  return `/questions/${encodeURIComponent(questionId)}/access`;
}

function authConfig(token: string) {
  return { headers: authHeaders(token) };
}

/** Explain question permissions and preview proposed changes. */
export default class QuestionAccessApi {
  /** Load collaborators visible to the question owner. */
  static async getBreakdown(
    token: string,
    questionId: string,
  ): Promise<QuestionAccessRead> {
    const { data } = await api.get<QuestionAccessRead>(
      `${accessPath(questionId)}/breakdown`,
      authConfig(token),
    );

    return data;
  }

  /** Explain the signed-in developer's question permissions. */
  static async getMyAccess(
    token: string,
    questionId: string,
  ): Promise<MyQuestionAccessRead> {
    const { data } = await api.get<MyQuestionAccessRead>(
      `${accessPath(questionId)}/me`,
      authConfig(token),
    );

    return data;
  }

  /** Preview an existing question permission change. */
  static async previewChange(
    token: string,
    questionId: string,
    payload: QuestionSharePreviewRequest,
    signal?: AbortSignal,
  ): Promise<QuestionSharePreviewRead> {
    const { data } = await api.post<QuestionSharePreviewRead>(
      `${accessPath(questionId)}/share-preview`,
      {
        target_user_id: payload.target_user_id,
        proposed_direct: payload.proposed_direct,
      },
      {
        ...authConfig(token),
        signal,
      },
    );

    return data;
  }
}
