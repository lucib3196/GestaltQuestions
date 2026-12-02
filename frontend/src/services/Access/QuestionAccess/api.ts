import ResourceAccessApi, { type GrantRead } from "../resourceAccessApi";
import type {
  CurrentQuestionAccess,
  QuestionAccess,
  QuestionAccessDetailRead,
  QuestionId,
  ResourceAccessRevokeResult,
  ShareableAccessLevel,
  ShareAccessPayload,
  ShareQuestionBatchResult,
  ShareQuestionsWithUsersPayload,
  UserId,
} from "./types";

function toQuestionAccess<T extends GrantRead>(grant: T) {
  const { resource_id, granted_to_id, ...access } = grant;
  return { ...access, question_id: resource_id, developer_id: granted_to_id };
}

export default class QuestionAccessApi {
  static async listAccessDetails(
    token: string,
    qid: QuestionId,
  ): Promise<QuestionAccessDetailRead[]> {
    const grants = await ResourceAccessApi.listAccessDetails(token, qid);
    return grants.map(toQuestionAccess);
  }

  static async retrieveAccess(
    token: string,
    qid: string,
  ): Promise<CurrentQuestionAccess> {
    const { resource_id, access_level, source } =
      await ResourceAccessApi.retrieve(token, qid, "question");
    return { question_id: resource_id, access_level, source };
  }

  static async listSharedWithMe(token: string): Promise<QuestionAccess[]> {
    const grants = await ResourceAccessApi.listGrants(
      token,
      "shared-with-me",
      "question",
    );
    return grants.map(toQuestionAccess);
  }

  static async listSharedByMe(token: string): Promise<QuestionAccess[]> {
    const grants = await ResourceAccessApi.listGrants(
      token,
      "shared-by-me",
      "question",
    );
    return grants.map(toQuestionAccess);
  }

  static async shareQuestion(
    token: string,
    questionId: QuestionId,
    payload: ShareAccessPayload,
  ): Promise<QuestionAccess> {
    const grant = await ResourceAccessApi.share(token, questionId, payload);
    return toQuestionAccess(grant);
  }

  static async shareQuestionsWithUsers(
    token: string,
    { question_ids, target_user_ids, level }: ShareQuestionsWithUsersPayload,
  ): Promise<ShareQuestionBatchResult> {
    const grants = await ResourceAccessApi.shareBatch(token, {
      resource_ids: question_ids,
      target_user_ids,
      level,
    });
    return { shared: grants.map(toQuestionAccess), failed: [] };
  }

  static async updateQuestionShare(
    token: string,
    questionId: QuestionId,
    targetUserId: UserId,
    level: ShareableAccessLevel,
  ): Promise<QuestionAccess> {
    const grant = await ResourceAccessApi.update(
      token,
      questionId,
      targetUserId,
      level,
    );
    return toQuestionAccess(grant);
  }

  static async unshareQuestion(
    token: string,
    questionId: QuestionId,
    targetUserId: UserId,
  ): Promise<ResourceAccessRevokeResult> {
    return ResourceAccessApi.revoke(token, questionId, targetUserId);
  }
}
