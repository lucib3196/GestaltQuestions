import type { Status } from "../../../shared/status";

export type { Status };

export type CollectionId = string;
export type QuestionId = string;

export type CollectionCustomization = {
  schema_version: 1;
  color: string | null;
  icon: string | null;
};
export type QuestionCollectionRead = {
  id: CollectionId | null;
  owner_id: string | null;
  title: string;
  status: Status | null;
  parent_id: CollectionId | null;
  description: string | null;
  customization: CollectionCustomization | null;
  created_at: string;
  updated_at: string;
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
  description?: string | null;
  customization?: CollectionCustomization;
  title: string;
};

export type UpdateCollectionPayload = {
  title?: string | null;
  description?: string | null;
  status?: Status | null;
  customization?: CollectionCustomization | null;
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
