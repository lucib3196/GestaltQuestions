import type { AccessLevel } from "../../../access";
import { hasAtLeast } from "../../../access/capabilities";
import type { QuestionEditorCapabilities } from "./types";

export function buildQuestionCapabilities(
  level: AccessLevel,
): QuestionEditorCapabilities {
  return {
    canView: hasAtLeast(level, "view"),
    canEdit: hasAtLeast(level, "edit"),
    canEditFiles: hasAtLeast(level, "edit"),
    canEditMetadata: hasAtLeast(level, "edit"),
    canDelete: hasAtLeast(level, "full"),
    canManageAccess: level === "owner",
  };
}
