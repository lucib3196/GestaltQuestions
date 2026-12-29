import { useEffect, useState } from "react";

import { useAuth } from "../../auth";
import { CollectionsApi, type QuestionCollectionRead } from "../api";

/** Load one route's collection, ignoring responses from superseded requests. */
export function useFetchCollection(
  collectionId: string,
  scope: "public" | "workspace",
) {
  const { user } = useAuth();
  const reader = scope === "workspace" ? user : null;
  const [revision, setRevision] = useState(0);
  const [collection, setCollection] = useState<QuestionCollectionRead | null>(
    null,
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        if (scope === "workspace" && !reader)
          throw new Error("Sign in to view this collection.");
        const data = reader
          ? await CollectionsApi.getCollection(
              await reader.getIdToken(),
              collectionId,
            )
          : await CollectionsApi.getPublishedCollection(collectionId);
        if (active) setCollection(data);
      } catch (err) {
        if (active) {
          setCollection(null);
          setError(
            err instanceof Error ? err.message : "Unable to load collection.",
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [collectionId, reader, scope, revision]);

  return {
    collection,
    loading,
    error,
    refresh: () => setRevision((value) => value + 1),
  };
}
