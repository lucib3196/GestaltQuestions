import type {
  QuestionAccess,
  QuestionId,
  ShareableAccessLevel,
  UserId,
} from "../types";

export type {
  AccessLevel,
  CurrentQuestionAccess,
  QuestionAccess,
  QuestionAccessDetailRead,
  QuestionId,
  ResourceAccessRevokeResult,
  ShareableAccessLevel,
  ShareAccessPayload,
  UpdateShareAccessPayload,
  UserId,
} from "../types";

export type ShareQuestionsWithUsersPayload = {
  question_ids: QuestionId[];
  target_user_ids: UserId[];
  level: ShareableAccessLevel;
};

export type ShareQuestionFailure = {
  question_id: QuestionId;
  target_user_id: UserId;
  reason: string;
};

export type ShareQuestionBatchResult = {
  shared: QuestionAccess[];
  failed: ShareQuestionFailure[];
};
