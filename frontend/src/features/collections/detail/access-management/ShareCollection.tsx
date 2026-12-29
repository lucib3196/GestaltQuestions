import { useState } from "react";
import { toast } from "react-toastify";

import { useResourceGrants } from "../../../access/hooks";
import AccessDetailList from "../../../access/sharing/AccessDetailList";
import ResourceSharing from "../../../access/sharing/ResourceSharing";
import type { QuestionCollectionRead } from "../../api";

const SHARE_TABS = [
  { id: "share", label: "Share collection" },
  { id: "access", label: "Who has access" },
] as const;

function CollectionShareHeader({
  collection,
}: {
  collection: QuestionCollectionRead;
}) {
  return (
    <div className="mb-5 border-b border-border pb-4">
      <p className="text-xs font-medium uppercase text-text-muted">
        Collection
      </p>
      <h3 className="mt-1 text-base font-semibold text-text">
        {collection.title}
      </h3>
    </div>
  );
}

export default function ShareCollection({
  collection,
}: {
  collection: QuestionCollectionRead;
}) {
  const [activeTab, setActiveTab] = useState<"share" | "access">("share");
  const {
    access,
    loading: loadingAccess,
    error,
    refresh,
  } = useResourceGrants(collection.id ?? "");

  return (
    <div className="w-full max-w-3xl">
      <div
        className="mb-5 flex gap-6 border-b border-border"
        role="tablist"
        aria-label="Collection sharing"
      >
        {SHARE_TABS.map((tab) => {
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              id={`collection-sharing-tab-${tab.id}`}
              type="button"
              role="tab"
              aria-selected={isActive}
              aria-controls={`collection-sharing-panel-${tab.id}`}
              onClick={() => setActiveTab(tab.id)}
              className={[
                "relative h-12 whitespace-nowrap px-1 text-sm font-semibold transition",
                "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/40 focus-visible:ring-offset-2 focus-visible:ring-offset-surface",
                isActive
                  ? "text-accent after:absolute after:inset-x-0 after:bottom-[-1px] after:h-0.5 after:rounded-full after:bg-accent"
                  : "text-text-muted hover:text-text",
              ].join(" ")}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {activeTab === "share" ? (
        <div
          id="collection-sharing-panel-share"
          role="tabpanel"
          aria-labelledby="collection-sharing-tab-share"
        >
          <ResourceSharing
            title="Share Collection"
            variant="borderless"
            preview={<CollectionShareHeader collection={collection} />}
            resourceIds={collection.id ? [collection.id] : []}
            onShared={() => {
              toast.success("Collection shared successfully.");
              refresh();
            }}
          />
        </div>
      ) : (
        <div
          id="collection-sharing-panel-access"
          role="tabpanel"
          aria-labelledby="collection-sharing-tab-access"
        >
          <AccessDetailList
            resourceId={collection.id ?? ""}
            access={access}
            loading={loadingAccess}
            error={error}
            onAccessChanged={refresh}
          />
        </div>
      )}
    </div>
  );
}
