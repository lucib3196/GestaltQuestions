import api from "../client";
import type {
  AccessLevel,
  AccessRecipient,
  ResourceAccessRevokeResult,
  ShareableAccessLevel,
  ShareAccessPayload,
  UserId,
} from "./types";

type ResourceType = "question" | "collection";

type CurrentAccessRead = {
  resource_id: string;
  resource_type: ResourceType;
  access_level: AccessLevel;
  source: "owner" | "direct";
};

export type GrantRead = {
  id: string;
  resource_id: string;
  granted_by_id: string | null;
  granted_to_id: string;
  access_level: AccessLevel;
  created_at: string;
  updated_at: string;
};

type GrantRecipientRead = GrantRead & AccessRecipient;

type BatchShare = {
  resource_ids: string[];
  target_user_ids: UserId[];
  level: ShareableAccessLevel;
};

const base = "/resource-access";

function resourcePath(resourceId: string) {
  return `${base}/${encodeURIComponent(resourceId)}`;
}

function sharePath(resourceId: string, userId: UserId) {
  return `${resourcePath(resourceId)}/shares/${encodeURIComponent(userId)}`;
}

function authConfig(token: string) {
  return { headers: { Authorization: `Bearer ${token}` } };
}

export default class ResourceAccessApi {
  static async retrieve(
    token: string,
    resourceId: string,
    resourceType: ResourceType,
  ): Promise<CurrentAccessRead> {
    const { data } = await api.get<CurrentAccessRead>(
      resourcePath(resourceId),
      authConfig(token),
    );
    if (data.resource_type !== resourceType) {
      throw new Error(`Resource is not a ${resourceType}`);
    }
    return data;
  }

  static async listGrants(
    token: string,
    direction: "shared-with-me" | "shared-by-me",
    resourceType: ResourceType,
  ): Promise<GrantRead[]> {
    const { data } = await api.get<GrantRead[]>(`${base}/${direction}`, {
      ...authConfig(token),
      params: { resource_type: resourceType },
    });
    return data;
  }

  static async listAccessDetails(
    token: string,
    resourceId: string,
  ): Promise<GrantRecipientRead[]> {
    const { data } = await api.get<GrantRecipientRead[]>(
      `${resourcePath(resourceId)}/shares`,
      authConfig(token),
    );
    return data;
  }

  static async share(
    token: string,
    resourceId: string,
    { target_user_id, level }: ShareAccessPayload,
  ): Promise<GrantRead> {
    const { data } = await api.post<GrantRead>(
      sharePath(resourceId, target_user_id),
      { level },
      authConfig(token),
    );
    return data;
  }

  static async shareBatch(
    token: string,
    payload: BatchShare,
  ): Promise<GrantRead[]> {
    const { data } = await api.post<GrantRead[]>(
      `${base}/shares/batch`,
      payload,
      authConfig(token),
    );
    return data;
  }

  static async update(
    token: string,
    resourceId: string,
    targetUserId: UserId,
    level: ShareableAccessLevel,
  ): Promise<GrantRead> {
    const { data } = await api.patch<GrantRead>(
      sharePath(resourceId, targetUserId),
      { level },
      authConfig(token),
    );
    return data;
  }

  static async revoke(
    token: string,
    resourceId: string,
    targetUserId: UserId,
  ): Promise<ResourceAccessRevokeResult> {
    await api.delete(sharePath(resourceId, targetUserId), authConfig(token));
    return { revoked: true };
  }
}
