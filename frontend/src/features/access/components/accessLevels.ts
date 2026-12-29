import type { ShareableAccessLevel } from "..";

export const editableAccessLevels = [
  "view",
  "edit",
  "full",
] as const satisfies readonly ShareableAccessLevel[];
