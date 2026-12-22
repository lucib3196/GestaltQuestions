export type CollectionAccessAction =
  | "canView"
  | "canAddQuestions"
  | "canRemoveQuestions"
  | "canUpdate"
  | "canCreateChild"
  | "canDelete"
  | "canManageAccess";

export type CollectionCapabilities = Record<CollectionAccessAction, boolean>;
