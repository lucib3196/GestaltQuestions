import { useDebounce } from "@uidotdev/usehooks";
import {
  ChevronLeft,
  ChevronRight,
  Search,
  SlidersHorizontal,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import { SearchBar } from "../../../../shared/components/SearchBar";
import { useAuth } from "../../../auth";
import CollectionsApi from "../../api/collectionsApi";
import type { SearchCollectionsParams } from "../../api/types";
import { useSearchCollections } from "../../hooks";
import type { CollectionControls, CollectionView } from "../types";
import { CollectionCard } from "./CollectionCard";
import { CollectionEmptyState } from "./CollectionEmptyState";
import { WorkspaceCollectionCard } from "./WorkspaceCollectionCard";

const DEFAULT_COLLECTION_LIMIT_OPTIONS = [2, 4, 6, 8];

type CollectionGridProps = {
  activeView: CollectionView;
  workspace?: CollectionControls & {
    update: (patch: Partial<CollectionControls>) => void;
  };
  refreshKey: number;
  collectionBasePath?: string;
  pageSizeOptions?: number[];
  initialPageSize?: number;
  enablePagination?: boolean;
};

export function CollectionGrid({
  activeView,
  workspace,
  refreshKey,
  collectionBasePath,
  pageSizeOptions = DEFAULT_COLLECTION_LIMIT_OPTIONS,
  initialPageSize = 4,
  enablePagination = true,
}: CollectionGridProps) {
  const [localTitle, setLocalTitle] = useState("");
  const [localLimit, setLocalLimit] = useState(initialPageSize);
  const title = workspace?.title ?? localTitle;
  const limit = workspace?.limit ?? localLimit;
  const [page, setPage] = useState(0);
  const [retry, setRetry] = useState(0);
  const Card = workspace ? WorkspaceCollectionCard : CollectionCard;
  function setTitle(value: string) {
    if (workspace) workspace.update({ title: value });
    else setLocalTitle(value);
    setPage(0);
  }
  function setLimit(value: number) {
    if (workspace) workspace.update({ limit: value });
    else setLocalLimit(value);
    setPage(0);
  }
  const [bookmarkedCollectionIds, setBookmarkedCollectionIds] = useState<
    Set<string>
  >(() => new Set());
  const [bookmarkRefreshKey, setBookmarkRefreshKey] = useState(0);
  const [bookmarkingCollectionId, setBookmarkingCollectionId] = useState<
    string | null
  >(null);
  const [bookmarkError, setBookmarkError] = useState<string | null>(null);
  const debouncedTitle = useDebounce(title, 250);
  const waitingForSearch = Boolean(workspace && debouncedTitle !== title);
  const navigate = useNavigate();
  const user = useAuth().user;
  const collectionRefreshKey = refreshKey + bookmarkRefreshKey + retry;

  const searchParams = useMemo<SearchCollectionsParams>(
    () => ({
      title: debouncedTitle.trim() || undefined,
      offset: enablePagination ? page * limit : undefined,
      limit: enablePagination ? limit + 1 : limit,
    }),
    [debouncedTitle, enablePagination, limit, page],
  );

  const { collections, loading, error } = useSearchCollections(
    searchParams,
    collectionRefreshKey,
    activeView,
  );
  const needsBookmarks =
    activeView !== "bookmarkedCollections" &&
    collections.some((collection) => collection.status === "published");

  useEffect(() => {
    let cancelled = false;

    async function fetchBookmarks() {
      if (!user || !needsBookmarks) {
        setBookmarkedCollectionIds(new Set());
        setBookmarkError(null);
        return;
      }

      try {
        const token = await user.getIdToken();
        const bookmarks = await CollectionsApi.getBookmarkedCollections(token);
        if (!cancelled) {
          setBookmarkedCollectionIds(
            new Set(
              bookmarks.flatMap((collection) =>
                collection.id ? [collection.id] : [],
              ),
            ),
          );
          setBookmarkError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setBookmarkError(
            err instanceof Error
              ? err.message
              : "Unable to load collection bookmarks.",
          );
        }
      }
    }

    fetchBookmarks();
    return () => {
      cancelled = true;
    };
  }, [needsBookmarks, user]);

  async function toggleBookmark(collection: (typeof collections)[number]) {
    const collectionId = collection.id;
    if (!user || !collectionId) return;

    setBookmarkingCollectionId(collectionId);
    setBookmarkError(null);
    try {
      const token = await user.getIdToken();
      const isBookmarked =
        activeView === "bookmarkedCollections" ||
        bookmarkedCollectionIds.has(collectionId);
      if (isBookmarked) {
        await CollectionsApi.removeCollectionBookmark(token, collectionId);
        setBookmarkedCollectionIds((currentIds) => {
          const nextIds = new Set(currentIds);
          nextIds.delete(collectionId);
          return nextIds;
        });
      } else {
        await CollectionsApi.addCollectionBookmark(token, collectionId);
        setBookmarkedCollectionIds((currentIds) =>
          new Set(currentIds).add(collectionId),
        );
      }
      if (activeView === "bookmarkedCollections") {
        setBookmarkRefreshKey((key) => key + 1);
      }
    } catch (err) {
      setBookmarkError(
        err instanceof Error
          ? err.message
          : "Unable to update this collection bookmark.",
      );
    } finally {
      setBookmarkingCollectionId(null);
    }
  }

  const hasSearch = title.trim().length > 0;
  const visibleCollections = enablePagination
    ? collections.slice(0, limit)
    : collections;
  const hasNextPage = enablePagination && collections.length > limit;

  const sizeControl = (
    <label className="flex items-center gap-2 text-sm font-medium text-text-muted">
      {!workspace && (
        <SlidersHorizontal className="size-4" aria-hidden="true" />
      )}
      <span>{workspace ? "Collections per page" : "Show"}</span>
      <select
        value={limit}
        onChange={(event) => {
          setLimit(Number(event.target.value));
        }}
        className="h-10 rounded-md border border-border bg-surface-secondary px-2 text-sm font-semibold text-text transition hover:border-border-strong focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20"
      >
        {pageSizeOptions.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </label>
  );
  return (
    <section
      className={
        workspace
          ? "min-w-0"
          : "min-h-96 rounded-lg border border-border bg-bg p-4 shadow-inner"
      }
    >
      {workspace ? (
        <label className="mb-4 flex min-h-11 items-center gap-2 rounded-md border border-border-strong bg-surface px-3 focus-within:border-accent">
          <Search
            className="size-4 shrink-0 text-text-muted"
            aria-hidden="true"
          />
          <input
            type="search"
            className="min-w-0 flex-1 py-2 text-sm outline-none placeholder:text-text-muted"
            aria-label="Search collections"
            placeholder="Search collections…"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
        </label>
      ) : (
        <div className="mb-4 flex flex-col gap-3 rounded-md border border-border bg-surface p-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex min-w-0 flex-1 items-center gap-2">
            <Search
              className="size-4 shrink-0 text-text-muted"
              aria-hidden="true"
            />
            <SearchBar
              value={title}
              setValue={setTitle}
              placeholder="Search collections..."
            />
          </div>

          {sizeControl}
        </div>
      )}

      {bookmarkError ? (
        <div
          role="alert"
          className="mb-4 rounded-md border border-warning-border bg-warning-muted px-4 py-3 text-sm font-medium text-warning"
        >
          {bookmarkError}
        </div>
      ) : null}

      {loading || waitingForSearch ? (
        <div
          role="status"
          className="flex min-h-72 items-center justify-center rounded-md border border-dashed border-border bg-surface text-sm font-medium text-text-muted"
        >
          Loading collections...
        </div>
      ) : error ? (
        <div
          role="alert"
          className="flex min-h-72 flex-wrap items-center justify-center gap-2 rounded-md border border-warning-border bg-warning-muted px-6 text-center text-sm font-medium text-warning"
        >
          {error}
          {workspace && (
            <button
              type="button"
              onClick={() => setRetry((n) => n + 1)}
              className="text-accent underline"
            >
              Retry
            </button>
          )}
        </div>
      ) : collections.length === 0 && hasSearch ? (
        <div
          role="status"
          className="flex min-h-72 flex-wrap items-center justify-center rounded-md border border-dashed border-border bg-surface px-6 text-center text-sm font-medium text-text-muted"
        >
          No collections match your search.
          {workspace && (
            <button
              type="button"
              onClick={() => setTitle("")}
              className="ml-2 text-accent underline"
            >
              Clear search
            </button>
          )}
        </div>
      ) : collections.length === 0 ? (
        <CollectionEmptyState activeView={activeView} />
      ) : (
        <div
          className={
            workspace
              ? "grid grid-cols-[repeat(auto-fill,minmax(min(100%,20rem),1fr))] gap-4"
              : "grid grid-cols-1 gap-4 md:grid-cols-2 2xl:grid-cols-3"
          }
        >
          {visibleCollections.map((collection) => (
            <Card
              key={collection.id ?? collection.title}
              collection={collection}
              isBookmarked={
                activeView === "bookmarkedCollections" ||
                bookmarkedCollectionIds.has(collection.id ?? "")
              }
              bookmarkDisabled={bookmarkingCollectionId === collection.id}
              onToggleBookmark={user ? toggleBookmark : undefined}
              onOpen={(selectedCollection) => {
                if (collectionBasePath && selectedCollection.id) {
                  navigate(
                    `${collectionBasePath}/${encodeURIComponent(selectedCollection.id)}`,
                  );
                  return;
                }
                navigate(
                  `/question_builder/collections/${selectedCollection.id}`,
                );
              }}
            />
          ))}
        </div>
      )}

      {enablePagination &&
        (page > 0 || visibleCollections.length > 0) &&
        !waitingForSearch &&
        !loading &&
        !error && (
          <nav
            aria-label="Collection pages"
            className={
              workspace
                ? "mt-5 flex flex-wrap items-center justify-end gap-3"
                : "mt-5 flex items-center justify-center gap-4"
            }
          >
            {workspace && sizeControl}
            <button
              type="button"
              onClick={() =>
                setPage((currentPage) => Math.max(0, currentPage - 1))
              }
              disabled={page === 0}
              className="inline-flex h-10 items-center gap-2 rounded-md border border-border bg-surface px-3 text-sm font-medium text-text transition hover:bg-surface-muted disabled:cursor-not-allowed disabled:opacity-50"
            >
              <ChevronLeft className="size-4" aria-hidden="true" />
              <span className={workspace ? "sr-only" : undefined}>
                Previous
              </span>
            </button>
            <span className="text-sm font-medium text-text-muted">
              Page {page + 1}
            </span>
            <button
              type="button"
              onClick={() => setPage((currentPage) => currentPage + 1)}
              disabled={!hasNextPage}
              className="inline-flex h-10 items-center gap-2 rounded-md border border-border bg-surface px-3 text-sm font-medium text-text transition hover:bg-surface-muted disabled:cursor-not-allowed disabled:opacity-50"
            >
              <span className={workspace ? "sr-only" : undefined}>Next</span>
              <ChevronRight className="size-4" aria-hidden="true" />
            </button>
          </nav>
        )}
    </section>
  );
}
