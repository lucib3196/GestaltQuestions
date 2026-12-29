import { useEffect, useState } from "react";

import { useAuth } from "../../auth";
import { type BatchShare, ResourceAccessApi, type ResourceType } from "..";

function useAccessRequest<T>(
  resourceId: string,
  load: (token: string, id: string) => Promise<T>,
) {
  const { user } = useAuth();
  const [access, setAccess] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    let active = true;
    async function request() {
      setLoading(true);
      setError(null);
      setAccess(null);
      try {
        if (!user || !resourceId)
          throw new Error("Sign in and select a resource.");
        const data = await load(await user.getIdToken(), resourceId);
        if (active) setAccess(data);
      } catch (err) {
        if (active)
          setError(
            err instanceof Error ? err.message : "Unable to load access.",
          );
      } finally {
        if (active) setLoading(false);
      }
    }
    void request();
    return () => {
      active = false;
    };
  }, [user, resourceId, load, revision]);
  return {
    access,
    loading,
    error,
    refresh: () => setRevision((current) => current + 1),
  };
}

const readers = {
  question: (token: string, id: string) =>
    ResourceAccessApi.retrieve(token, id, "question"),
  collection: (token: string, id: string) =>
    ResourceAccessApi.retrieve(token, id, "collection"),
};

export function useResourceAccess(id: string, type: ResourceType) {
  return useAccessRequest(id, readers[type]);
}

export function useResourceGrants(id: string) {
  const { access, ...state } = useAccessRequest(
    id,
    ResourceAccessApi.listAccessDetails,
  );
  return { access: access ?? [], ...state };
}

export function useShareResources() {
  const { user } = useAuth();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function share(payload: BatchShare) {
    if (
      !user ||
      !payload.resource_ids.length ||
      !payload.target_user_ids.length
    ) {
      setError("Select a resource and at least one person to share with.");
      return null;
    }
    setLoading(true);
    setError(null);
    try {
      return await ResourceAccessApi.shareBatch(
        await user.getIdToken(),
        payload,
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to share this resource.",
      );
      return null;
    } finally {
      setLoading(false);
    }
  }
  return { share, loading, error };
}
