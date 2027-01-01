import type { WorkspaceCollectionView } from "./types";

export const COLLECTION_VIEW_OPTIONS = [
  { id: "myCollections", label: "My collections" },
  { id: "sharedByMe", label: "Shared by me" },
  { id: "sharedWithMe", label: "Shared with me" },
] as const satisfies readonly { id: WorkspaceCollectionView; label: string }[];
