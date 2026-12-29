import api, { authHeaders } from "../../shared/api/client";
import type {
  BatchShare,
  CurrentAccessRead,
  GrantRead,
  GrantRecipientRead,
  ListedGrantRead,
  ResourceType,
  ShareableAccessLevel,
} from "./types";

const base = "/resource-access";

function resourcePath(resourceId: string) {
  return `${base}/${encodeURIComponent(resourceId)}`;
}

function sharePath(resourceId: string, userId: string) {
  return `${resourcePath(resourceId)}/shares/${encodeURIComponent(userId)}`;
}

function authConfig(token: string) {
  return { headers: authHeaders(token) };
}

/** Read direct grants and manage resource sharing. */
export default class ResourceAccessApi {
  /** Read the owner or direct grant for a single resource. */
  static async retrieve(
    token: string,
    resourceId: string,
    resourceType: ResourceType,
  ): Promise<CurrentAccessRead> {
    const { data } = await api.get<CurrentAccessRead>(
      resourcePath(resourceId),
      authConfig(token),
    );
    if (
      data.resource_type !== resourceType ||
      data.resource_id !== resourceId
    ) {
      throw new Error(`Resource is not a ${resourceType}`);
    }
    return data;
  }

  /** List grants for one resource type and direction. */
  static async listGrants(
    token: string,
    direction: "shared-with-me" | "shared-by-me",
    resourceType: ResourceType,
  ): Promise<ListedGrantRead[]> {
    const { data } = await api.get<ListedGrantRead[]>(`${base}/${direction}`, {
      ...authConfig(token),
      params: { resource_type: resourceType },
    });
    return data;
  }

  /** Load direct grants with recipient account details. */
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

  /** Grant the selected accounts access to one or more resources. */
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

  /** Update the permission for a recipient account. */
  static async update(
    token: string,
    resourceId: string,
    targetUserId: string,
    level: ShareableAccessLevel,
  ): Promise<GrantRead> {
    const { data } = await api.patch<GrantRead>(
      sharePath(resourceId, targetUserId),
      { level },
      authConfig(token),
    );
    return data;
  }

  /** Remove a recipient account’s direct grant. */
  static async revoke(
    token: string,
    resourceId: string,
    targetUserId: string,
  ): Promise<void> {
    await api.delete(sharePath(resourceId, targetUserId), authConfig(token));
  }
}
