import { useEffect, useState } from "react";

import { ResourceAccessApi } from "../../access";
import { useAuth } from "../../auth";
import CollectionsApi from "../api/collectionsApi";
import type {
  QuestionCollectionRead,
  SearchCollectionsParams,
} from "../api/types";
import type { CollectionView } from "../library/types";

function filterCollections(
  results: QuestionCollectionRead[],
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
  const local = view === "sharedWithMe" || view === "bookmarkedCollections";
  const serverQuery = local ? undefined : search;
  const [results, setResults] = useState<QuestionCollectionRead[]>([]);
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
      if (view === "sharedWithMe") {
        const grants = await ResourceAccessApi.listGrants(
          token,
          "shared-with-me",
          "collection",
        );
        if (cancelled) return [];
        return Promise.all(
          grants.map(({ resource_id }) =>
            CollectionsApi.getCollection(token, resource_id),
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
