import { useState } from "react";
import { useParams } from "react-router-dom";

import { Modal } from "../../../../shared/components/Modal";
import { normalizeStatus } from "../../../../shared/status";
import { AccessBadge } from "../../../access/components";
import { useResourceAccess } from "../../../access/hooks";
import { ManageAccessDialog } from "../../../access/sharing/ManageAccessDialog";
import AddQuestionsToCollection from "../../add-questions";
import type { Status } from "../../api";
import { useFetchCollection } from "../../hooks";
import { buildCollectionCapabilities } from "../access/capabilities";
import { CollectionDetailHeader } from "../components/CollectionDetailHeader";
import {
  CollectionDetailEmpty,
  CollectionDetailError,
  CollectionDetailLoading,
} from "../components/CollectionDetailStates";
import CollectionInfo from "../components/CollectionInfo";
import { CollectionQuestionsTabs } from "../components/CollectionQuestionsTabs";
import { CollectionVisibilityFooter } from "../components/CollectionVisibilityFooter";
import { CollectionHeroIcon } from "../components/customization/CollectionHeroIcon";
import { useUpdateSingleCollection } from "../hooks/useUpdateSingleCollection";
import { CollectionQuestionView } from "../question-view/CollectionQuestionView";
function CollectionViewData({ collectionId }: { collectionId: string }) {
  const [showQuestion, setShowQuestion] = useState<boolean>(false);
  const [isEditingCollection, setIsEditingCollection] = useState(false);
  const [showShare, setShowShare] = useState<boolean>(false);
  const [statusUpdateError, setStatusUpdateError] = useState<string | null>(
    null,
  );
  const { collection, loading, error, refresh } = useFetchCollection(
    collectionId,
    "workspace",
  );
  const {
    access,
    loading: loadingAccess,
    error: accessError,
  } = useResourceAccess(collectionId, "collection");
  const { updateCollection, loading: isUpdatingStatus } =
    useUpdateSingleCollection();

  if (loading || loadingAccess) {
    return <CollectionDetailLoading />;
  }

  if (error) {
    return <CollectionDetailError message={error} />;
  }

  if (!collection) {
    return <CollectionDetailEmpty />;
  }

  const level =
    access?.access_level ?? (collection.status === "published" ? "view" : null);
  if (!level)
    return (
      <CollectionDetailError
        message={accessError ?? "You do not have access to this collection."}
      />
    );
  const capabilities = buildCollectionCapabilities(level);
  const questionCount = collection.question_ids.length;
  const status = normalizeStatus(collection.status) as Status;

  const handleStatusToggle = async () => {
    if (!collection.id || isUpdatingStatus) return;
    setStatusUpdateError(null);
    const updated = await updateCollection(collection.id, {
      status: status === "published" ? "draft" : "published",
    });
    if (!updated) {
      setStatusUpdateError("Unable to update collection status.");
      return;
    }
    refresh();
  };

  if (isEditingCollection) {
    return (
      <section className="min-h-180 rounded-lg border border-border bg-surface p-6 text-text shadow-soft">
        <CollectionInfo
          collection={collection}
          mode="edit"
          onCancelEdit={() => setIsEditingCollection(false)}
          onSaved={() => {
            setIsEditingCollection(false);
            refresh();
          }}
        />
      </section>
    );
  }

  return (
    <section className="min-h-180 rounded-lg border border-border bg-surface p-6 text-text shadow-soft">
      <AccessBadge level={level} resourceType="collection" />
      <CollectionDetailHeader
        title={collection.title}
        canAddQuestions={capabilities.canAddQuestions}
        canManageAccess={capabilities.canManageAccess}
        canUpdate={capabilities.canUpdate}
        status={status}
        isUpdatingStatus={isUpdatingStatus}
        onAddQuestions={() => setShowQuestion((prev) => !prev)}
        onManageAccess={() => setShowShare(true)}
        onEditDetails={() => setIsEditingCollection(true)}
        onToggleStatus={handleStatusToggle}
      />
      {statusUpdateError && (
        <p role="alert" className="mt-3 text-sm font-medium text-warning">
          {statusUpdateError}
        </p>
      )}
      {showShare && capabilities.canManageAccess && (
        <ManageAccessDialog
          resourceId={collectionId}
          resourceType="collection"
          title={collection.title}
          onClose={() => setShowShare(false)}
        />
      )}

      <div className="mt-8 flex flex-col gap-6 xl:flex-row xl:items-center">
        <CollectionHeroIcon customization={collection.customization} />

        <CollectionInfo
          collection={collection}
          mode="view"
          onCancelEdit={() => setIsEditingCollection(false)}
          onSaved={() => {
            setIsEditingCollection(false);
            refresh();
          }}
        />
      </div>

      <CollectionQuestionsTabs questionCount={questionCount} />

      <CollectionQuestionView
        collection={collection}
        capabilities={capabilities}
        onAddQuestions={() => setShowQuestion(true)}
        onCollectionChanged={refresh}
      />

      <CollectionVisibilityFooter status={status} />

      {showQuestion && (
        <Modal setShowModal={(val) => setShowQuestion(val)} variant="default">
          <AddQuestionsToCollection
            collection={collection}
            onQuestionsAdded={() => {
              setShowQuestion(false);
              refresh();
            }}
          />
        </Modal>
      )}
    </section>
  );
}

export default function CollectionView() {
  const { collectionId } = useParams<{ collectionId: string }>();
  return collectionId ? (
    <CollectionViewData key={collectionId} collectionId={collectionId} />
  ) : (
    <CollectionDetailEmpty />
  );
}
