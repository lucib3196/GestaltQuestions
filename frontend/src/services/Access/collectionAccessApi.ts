import type {
  ShareCollectionBatchResult,
  ShareCollectionsWithUsersPayload,
} from "../Sharing";
import ResourceAccessApi, { type GrantRead } from "./resourceAccessApi";
import type {
  CollectionAccess,
  CollectionAccessDetailRead,
  CollectionId,
  CurrentCollectionAccess,
  ResourceAccessRevokeResult,
  ShareableAccessLevel,
  ShareAccessPayload,
  UserId,
} from "./types";

function toCollectionAccess<T extends GrantRead>(grant: T) {
  const { resource_id, granted_to_id, ...access } = grant;
  return { ...access, collection_id: resource_id, developer_id: granted_to_id };
}

export default class CollectionAccessApi {
  static async retrieveAccess(
    token: string,
    collectionId: CollectionId,
  ): Promise<CurrentCollectionAccess> {
    const { resource_id, access_level, source } =
      await ResourceAccessApi.retrieve(token, collectionId, "collection");
    return { collection_id: resource_id, access_level, source };
  }

  static async listSharedWithMe(token: string): Promise<CollectionAccess[]> {
    const grants = await ResourceAccessApi.listGrants(
      token,
      "shared-with-me",
      "collection",
    );
    return grants.map(toCollectionAccess);
  }

  static async listSharedCollections(
    token: string,
  ): Promise<CollectionAccess[]> {
    return CollectionAccessApi.listSharedWithMe(token);
  }

  static async listAccessDetails(
    token: string,
    collectionId: CollectionId,
  ): Promise<CollectionAccessDetailRead[]> {
    const grants = await ResourceAccessApi.listAccessDetails(
      token,
      collectionId,
    );
    return grants.map(toCollectionAccess);
  }

  static async shareCollection(
    token: string,
    collectionId: CollectionId,
    payload: ShareAccessPayload,
  ): Promise<CollectionAccess> {
    const grant = await ResourceAccessApi.share(token, collectionId, payload);
    return toCollectionAccess(grant);
  }

  static async shareCollectionsWithUsers(
    token: string,
    {
      collection_ids,
      target_user_ids,
      level,
    }: ShareCollectionsWithUsersPayload,
  ): Promise<ShareCollectionBatchResult> {
    const grants = await ResourceAccessApi.shareBatch(token, {
      resource_ids: collection_ids,
      target_user_ids,
      level,
    });
    return { shared: grants.map(toCollectionAccess), failed: [] };
  }

  static async updateCollectionShare(
    token: string,
    collectionId: CollectionId,
    targetUserId: UserId,
    level: ShareableAccessLevel,
  ): Promise<CollectionAccess> {
    const grant = await ResourceAccessApi.update(
      token,
      collectionId,
      targetUserId,
      level,
    );
    return toCollectionAccess(grant);
  }

  static async unshareCollection(
    token: string,
    collectionId: CollectionId,
    targetUserId: UserId,
  ): Promise<ResourceAccessRevokeResult> {
    return ResourceAccessApi.revoke(token, collectionId, targetUserId);
  }
}
