import { useEffect, useState } from "react";

import { ResourceAccessApi } from "../../access";
import { useAuth } from "../../auth";
import CollectionsApi from "../api/collectionsApi";
import type { SearchCollectionsParams } from "../api/types";
import type { CollectionView, ListedCollection } from "../library/types";

function filterCollections(
  results: ListedCollection[],
  { title, offset, limit }: SearchCollectionsParams,
) {
  const term = title?.trim().toLowerCase();
  const filtered = term
    ? results.filter((collection) =>
        collection.title.toLowerCase().includes(term),
      )
    : results;
  const start = offset ?? 0;
  return filtered.slice(start, start + (limit ?? 10));
}

export function useSearchCollections(
  search: SearchCollectionsParams,
  refreshKey = 0,
  view: CollectionView = "myCollections",
) {
  const { user } = useAuth();
  const reader = view === "publicCollections" ? null : user;
  const local =
    view === "sharedByMe" ||
    view === "sharedWithMe" ||
    view === "bookmarkedCollections";
  const serverQuery = local ? undefined : search;
  const [results, setResults] = useState<ListedCollection[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      if (view === "publicCollections") {
        return CollectionsApi.searchPublishedCollections(serverQuery);
      }
      if (!reader) throw new Error("Sign in to search collections.");
      const token = await reader.getIdToken();
      if (view === "bookmarkedCollections") {
        return CollectionsApi.getBookmarkedCollections(token);
      }
      if (view === "sharedByMe" || view === "sharedWithMe") {
        const incoming = view === "sharedWithMe";
        const grants = await ResourceAccessApi.listGrants(
          token,
          incoming ? "shared-with-me" : "shared-by-me",
          "collection",
        );
        if (cancelled) return [];
        // Outgoing grants include one record per recipient.
        const uniqueGrants = new Map(
          grants.map((grant) => [grant.resource_id, grant]),
        );
        return Promise.all(
          Array.from(
            uniqueGrants.values(),
            async ({ resource_id, access_level }) => ({
              ...(await CollectionsApi.getCollection(token, resource_id)),
              recipientRole: incoming ? access_level : undefined,
            }),
          ),
        );
      }
      return CollectionsApi.getCollections(token, serverQuery);
    }

    async function searchCollections() {
      setLoading(true);
      setError(null);
      try {
        const data = await load();
        if (!cancelled) setResults(data);
      } catch (err) {
        if (!cancelled) {
          setResults([]);
          setError(
            err instanceof Error
              ? err.message
              : "Unable to search collections.",
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    searchCollections();

    return () => {
      cancelled = true;
    };
  }, [refreshKey, serverQuery, reader, view]);

  return {
    collections: local ? filterCollections(results, search) : results,
    loading,
    error,
  };
}
