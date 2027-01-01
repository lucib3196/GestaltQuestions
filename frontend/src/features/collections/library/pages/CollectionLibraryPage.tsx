import { useState } from "react";

import { Modal } from "../../../../shared/components/Modal";
import { LibraryViews } from "../../../workspace/components/LibraryViews";
import { useLibraryView } from "../../../workspace/useLibraryView";
import { CollectionGrid } from "../components/CollectionGrid";
import CollectionsHeader from "../components/CollectionsHeader";
import CreateCollectionForm from "../components/CreateCollectionForm";
import { COLLECTION_VIEW_OPTIONS } from "../constants";
import type { CollectionControls, WorkspaceCollectionView } from "../types";

export default function CollectionLibrary() {
  const [activeView, setActiveView] = useLibraryView(COLLECTION_VIEW_OPTIONS);
  const [controls, setControls] = useState<
    Partial<Record<WorkspaceCollectionView, CollectionControls>>
  >({});
  const current = controls[activeView] ?? { title: "", limit: 4 };
  const [showCreate, setShowCreate] = useState<boolean>(false);
  const [collectionsRefreshKey, setCollectionsRefreshKey] = useState(0);

  return (
    <>
      <div className="flex min-w-0 flex-col gap-4">
        <CollectionsHeader onCreateCollection={() => setShowCreate(true)} />
        <LibraryViews
          label="Collection views"
          options={COLLECTION_VIEW_OPTIONS}
          value={activeView}
          onChange={setActiveView}
        />
        <CollectionGrid
          key={activeView}
          activeView={activeView}
          refreshKey={collectionsRefreshKey}
          workspace={{
            ...current,
            update: (patch) =>
              setControls((previous) => ({
                ...previous,
                [activeView]: { ...current, ...patch },
              })),
          }}
        />
      </div>
      {showCreate ? (
        <Modal variant="small" setShowModal={(val) => setShowCreate(val)}>
          <CreateCollectionForm
            onCancel={() => setShowCreate(false)}
            onCreated={() => {
              setShowCreate(false);
              setCollectionsRefreshKey((key) => key + 1);
            }}
          />
        </Modal>
      ) : null}
    </>
  );
}
