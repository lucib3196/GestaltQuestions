import type { AccessLevel } from "../../../access";
import { hasAtLeast } from "../../../access/capabilities";
import type { CollectionCapabilities } from "./types";

export function buildCollectionCapabilities(
  level: AccessLevel,
): CollectionCapabilities {
  return {
    canView: hasAtLeast(level, "view"),
    canAddQuestions: hasAtLeast(level, "edit"),
    canRemoveQuestions: hasAtLeast(level, "edit"),
    canUpdate: hasAtLeast(level, "full"),
    canCreateChild: hasAtLeast(level, "full"),
    canDelete: level === "owner",
    canManageAccess: level === "owner",
  };
}
