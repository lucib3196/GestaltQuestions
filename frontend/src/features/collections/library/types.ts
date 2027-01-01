import type { AccessLevel } from "../../access/types";
import type { QuestionCollectionRead } from "../api/types";

export type WorkspaceCollectionView =
  | "myCollections"
  | "sharedByMe"
  | "sharedWithMe";

export type CollectionView =
  | WorkspaceCollectionView
  | "publicCollections"
  | "bookmarkedCollections";

export type ListedCollection = QuestionCollectionRead & {
  recipientRole?: AccessLevel;
};

export type CollectionControls = { title: string; limit: number };
