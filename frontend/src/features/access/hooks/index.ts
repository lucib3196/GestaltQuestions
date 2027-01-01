import { useEffect, useRef, useState } from "react";

import { useAuth } from "../../auth";
import {
  type GrantRecipientRead,
  ResourceAccessApi,
  type ResourceType,
} from "..";
import {
  type AccessChange,
  accessFailure,
  saveAccessChange,
} from "../sharing/sharing";

export function useAccessRequest<T>(
  resourceId: string,
  load: (token: string, id: string) => Promise<T>,
) {
  const { user } = useAuth();
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState<{
    user: typeof user;
    id: string;
    load: typeof load;
    revision: number;
    data: T | null;
    error: unknown;
  } | null>(null);

  useEffect(() => {
    let active = true;
    async function request() {
      try {
        if (!user || !resourceId)
          throw new Error("Sign in and select a resource.");
        const data = await load(await user.getIdToken(), resourceId);
        if (active)
          setResult({
            user,
            id: resourceId,
            load,
            revision,
            data,
            error: null,
          });
      } catch (error) {
        if (active)
          setResult({
            user,
            id: resourceId,
            load,
            revision,
            data: null,
            error,
          });
      }
    }
    void request();
    return () => {
      active = false;
    };
  }, [user, resourceId, load, revision]);

  const current =
    result?.id === resourceId &&
    result.user === user &&
    result.load === load &&
    result.revision === revision
      ? result
      : null;
  return {
    access: current?.data ?? null,
    error: current?.error,
    loading: !current,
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
  const { error, ...state } = useAccessRequest(id, readers[type]);
  return {
    ...state,
    error: error
      ? error instanceof Error
        ? error.message
        : "Unable to load access."
      : null,
  };
}

const emptyGrants: GrantRecipientRead[] = [];

export function useResourceGrants(id: string) {
  const { access, error, ...state } = useAccessRequest(
    id,
    ResourceAccessApi.listAccessDetails,
  );
  return {
    access: access ?? emptyGrants,
    error: error ? accessFailure(error).message : null,
    ...state,
  };
}

export function useShareResources(onChanged: (change: AccessChange) => void) {
  const { user } = useAuth();
  const lock = useRef(false);
  const [saving, setSaving] = useState(false);
  const [failure, setFailure] = useState<ReturnType<
    typeof accessFailure
  > | null>(null);
  const [success, setSuccess] = useState("");

  async function save(change: AccessChange) {
    if (!user || lock.current) return false;
    lock.current = true;
    setSaving(true);
    setFailure(null);
    setSuccess("");
    try {
      const message = await saveAccessChange(await user.getIdToken(), change);
      setSuccess(message);
    } catch (error) {
      const issue = accessFailure(error, change);
      setFailure(issue);
      if (
        issue.reason === "duplicate" &&
        change.kind === "invite" &&
        change.payload.resource_ids.length === 1
      )
        onChanged(change);
      return false;
    } finally {
      lock.current = false;
      setSaving(false);
    }
    onChanged(change);
    return true;
  }
  return { save, saving, failure, success };
}
