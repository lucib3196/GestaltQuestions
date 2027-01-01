import { isAxiosError } from "axios";

import ResourceAccessApi from "../resourceAccessApi";
import type { BatchShare, ShareableAccessLevel } from "../types";

export function questionSharingLabel(count: number) {
  return count > 1 ? `Share ${count} questions` : "Manage access";
}

export type AccessChange =
  | { kind: "invite"; payload: BatchShare }
  | {
      kind: "update";
      resourceId: string;
      userId: string;
      level: ShareableAccessLevel;
    }
  | { kind: "remove"; resourceId: string; userId: string };

export async function saveAccessChange(token: string, change: AccessChange) {
  switch (change.kind) {
    case "invite":
      await ResourceAccessApi.shareBatch(token, change.payload);
      return "Access shared.";
    case "update":
      await ResourceAccessApi.update(
        token,
        change.resourceId,
        change.userId,
        change.level,
      );
      return "Role updated.";
    case "remove":
      await ResourceAccessApi.revoke(token, change.resourceId, change.userId);
      return "Permission removed.";
  }
}

export function accessFailure(error: unknown, change?: AccessChange) {
  const response = isAxiosError(error) ? error.response : undefined;
  const detail = response?.data?.detail;
  if (response?.status === 401 || response?.status === 403) {
    return {
      reason: "permission",
      message:
        "Unable to manage access. Check your account and permissions, then reopen this dialog.",
    };
  }
  if (
    change?.kind === "invite" &&
    response?.status === 400 &&
    typeof detail === "string" &&
    detail.endsWith("Access already exists")
  ) {
    return {
      reason: "duplicate",
      message:
        change.payload.resource_ids.length > 1
          ? "No changes saved. At least one person already has direct access to a selected question. Adjust the people or questions and try again."
          : "No changes saved. Someone already has a role in this collection. Use their role menu below to change it.",
    };
  }
  if (!response)
    return {
      reason: "network",
      message:
        "Could not reach the server. Check your connection and try again.",
    };
  return {
    reason: "request",
    message: change
      ? "Couldn't save changes. Review your selection and try again."
      : "Couldn't load people with access. Try again.",
  };
}
