import type { QuestionRead } from "../Questions";
import type { Status } from "../Status";

export type { Status };

export type CollectionId = string;
export type QuestionId = string;

export type CollectionCustomization = {
  schema_version: number;
  color: string | null;
  icon: string | null;
};
export type QuestionCollection = {
  id: CollectionId | null;
  owner_id: string | null;
  title: string;
  status: Status;
  parent_id: CollectionId | null;
  children?: QuestionCollection[];
  description: string | null;
  customization: CollectionCustomization | null;
  created_at: string;
  updated_at: string;
};

export type QuestionCollectionRead = QuestionCollection & {
  question_ids: QuestionId[];
  subcollections_len: number;
};

export type QuestionCollectionMembership = {
  id: CollectionId;
  title: string;
};

export type QuestionCollectionLink = {
  question_id: QuestionId | null;
  collection_id: CollectionId | null;
};

export type CreateCollectionPayload = {
  title: string;
  parent_id?: CollectionId | null;
};

export type UpdateCollectionPayload = {
  title?: string | null;
  description?: string | null;
  status?: Status | null;
  customization?: CollectionCustomization | null;
  parent_id?: CollectionId | null;
};

export type ListCollectionsParams = {
  offset?: number | null;
  limit?: number | null;
};

export type SearchCollectionsParams = {
  collection_id?: CollectionId | null;
  title?: string | null;
  offset?: number | null;
  limit?: number | null;
};

export type AddQuestionToCollectionPayload = {
  question_id: QuestionId;
};

export type CollectionQuestion = QuestionRead;
export type CollectionQuestionSummary = Pick<
  CollectionQuestion,
  "id" | "title"
>;
