import { useState } from "react";

import { AnchoredPopover } from "../../../../shared/components/AnchoredPopover";
import {
  ColumnVisibilityPanel,
  useTableBaseContext,
} from "../../../../shared/table";
import {
  BulkShareDialog,
  ManageAccessDialog,
} from "../../../access/sharing/ManageAccessDialog";
import { questionSharingLabel } from "../../../access/sharing/sharing";
import {
  getQuestionBookmarkActionLabel,
  useQuestionBookmarks,
} from "../../bookmarks/questionBookmarksContext";
import { useQuestionMetadata } from "../../hooks";
import { QuestionTableToolbar } from "../../tables/toolbar/QuestionTableToolbar";
import { AddToCollectionsPopover } from "../popovers/AddToCollectionsPopover";
import {
  type ManageableQuestionsActionId,
  manageableQuestionsToolbarActions,
} from "./config/manageableQuestionsToolbarConfig";
import { useManageableQuestionsToolbarActions } from "./hooks/useManageableQuestionsToolbarActions";

export function ManageableQuestionsToolbar({
  sharedByMe = false,
}: {
  sharedByMe?: boolean;
}) {
  const [openPopup, setOpenPopup] =
    useState<ManageableQuestionsActionId | null>(null);
  const selectedQuestionIds = useTableBaseContext((s) => s.selectedIds);
  const [sharingIds, setSharingIds] = useState<string[]>([]);
  const refreshRows = useTableBaseContext((s) => s.refreshRows);
  const clearSelectedIds = useTableBaseContext((s) => s.clearSelectedIds);
  const closeSharing = () => setSharingIds([]);
  const handlePopUp = (val: ManageableQuestionsActionId) => {
    if (val === openPopup) {
      setOpenPopup(null);
    } else {
      setOpenPopup(val);
    }
  };
  const { actionHandlers } = useManageableQuestionsToolbarActions(
    selectedQuestionIds,
    () => {
      setOpenPopup(null);
      setSharingIds(selectedQuestionIds);
    },
    handlePopUp,
  );
  const columnDefs = useTableBaseContext((s) => s.columnDefs);
  const columnFilters = useTableBaseContext((s) => s.columnFilters);
  const {
    bookmarkedQuestionIds,
    loading: bookmarksLoading,
    pendingQuestionIds,
  } = useQuestionBookmarks();

  return (
    <>
      <QuestionTableToolbar
        actionHandlers={actionHandlers}
        actions={manageableQuestionsToolbarActions.map((action) =>
          action.id === "bookmark"
            ? {
                ...action,
                label: getQuestionBookmarkActionLabel(
                  selectedQuestionIds,
                  bookmarkedQuestionIds,
                ),
              }
            : action.id === "shareQuestion"
              ? {
                  ...action,
                  label: questionSharingLabel(selectedQuestionIds.length),
                }
              : action,
        )}
        openPopover={openPopup}
        onClosePopover={() => setOpenPopup(null)}
        isActionDisabled={(action) => {
          const base = Boolean(
            action.requiresSelection && !selectedQuestionIds.length,
          );
          if (action.id === "clearFilters") {
            return Object.keys(columnFilters).length === 0;
          }
          if (action.id === "bookmark") {
            return (
              base ||
              bookmarksLoading ||
              selectedQuestionIds.some((id) => pendingQuestionIds.has(id))
            );
          }
          return base;
        }}
        renderActionPopover={(action) => {
          if (openPopup === "tableFilters" && action.id === "tableFilters") {
            return (
              <AnchoredPopover>
                <ColumnVisibilityPanel columns={columnDefs} />
              </AnchoredPopover>
            );
          }
          if (openPopup === "collections" && action.id === "collections") {
            return (
              <AnchoredPopover size="lg">
                <AddToCollectionsPopover onClose={() => setOpenPopup(null)} />
              </AnchoredPopover>
            );
          }
        }}
      />
      {sharingIds.length === 1 && (
        <QuestionAccessDialog
          key={sharingIds[0]}
          id={sharingIds[0]}
          onClose={closeSharing}
          onAccessChanged={(removedLastGrant) => {
            refreshRows();
            if (sharedByMe && removedLastGrant) clearSelectedIds();
          }}
        />
      )}
      {sharingIds.length > 1 && (
        <BulkShareDialog
          resourceIds={sharingIds}
          onClose={closeSharing}
          onAccessChanged={refreshRows}
        />
      )}
    </>
  );
}

function QuestionAccessDialog({
  id,
  onClose,
  onAccessChanged,
}: {
  id: string;
  onClose: () => void;
  onAccessChanged: (removedLastGrant: boolean) => void;
}) {
  const { questionMetadata, error } = useQuestionMetadata(id);
  if (error)
    return (
      <div role="alert" className="text-sm text-text">
        Unable to load the question.{" "}
        <button
          type="button"
          className="text-accent underline"
          onClick={onClose}
        >
          Dismiss
        </button>
      </div>
    );
  if (!questionMetadata)
    return (
      <p role="status" className="text-sm text-text-muted">
        Loading question…
      </p>
    );
  return (
    <ManageAccessDialog
      resourceId={id}
      resourceType="question"
      title={questionMetadata.title || "Untitled question"}
      onAccessChanged={onAccessChanged}
      onClose={onClose}
    />
  );
}
