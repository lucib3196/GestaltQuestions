import { useState } from "react";
import { useShallow } from "zustand/react/shallow";

import { AnchoredPopover } from "../../../../shared/components/AnchoredPopover";
import {
  ColumnVisibilityPanel,
  useTableBaseContext,
} from "../../../../shared/table";
import type { TableStore } from "../../../../shared/table/state";
import { buildQuestionLibraryToolbarActions } from "../../../questions/library/toolbar/constants";
import { QuestionTableToolbar } from "../../../questions/tables/toolbar/QuestionTableToolbar";
import { useRemoveQuestionsFromCollection } from "../../hooks";
import type { CollectionQuestionSchema } from "./collectionQuestionTableConfig";

type CollectionQuestionActionId =
  | "removeFromCollection"
  | "tableFilters"
  | "clearFilters";

export function CollectionQuestionsToolbar({
  collectionId,
  canRemove,
  onCollectionChanged,
}: {
  collectionId: string;
  canRemove: boolean;
  onCollectionChanged: () => void;
}) {
  const [openPopup, setOpenPopup] = useState<CollectionQuestionActionId | null>(
    null,
  );
  const {
    selectedIds,
    columnDefs,
    columnFilters,
    clearSelectedIds,
    clearColumnFilters,
  } = useTableBaseContext(
    useShallow((state: TableStore<CollectionQuestionSchema>) => ({
      selectedIds: state.selectedIds,
      columnDefs: state.columnDefs,
      columnFilters: state.columnFilters,
      clearSelectedIds: state.clearSelectedIds,
      clearColumnFilters: state.clearColumnFilters,
    })),
  );
  const { removeQuestionsFromCollection, loading } =
    useRemoveQuestionsFromCollection();
  const actions =
    buildQuestionLibraryToolbarActions<CollectionQuestionActionId>(
      ["removeFromCollection", "tableFilters", "clearFilters"],
      {
        removeFromCollection: { visible: canRemove, placement: "primary" },
        tableFilters: { label: "Columns", placement: "primary" },
        clearFilters: { placement: "primary" },
      },
    );

  async function removeSelected() {
    if (!canRemove || loading || !selectedIds.length) return;
    let succeeded = false;
    await removeQuestionsFromCollection(collectionId, selectedIds, {
      onSuccess: () => {
        succeeded = true;
      },
    });
    if (!succeeded) return;
    clearSelectedIds();
    onCollectionChanged();
  }

  return (
    <QuestionTableToolbar<CollectionQuestionActionId>
      actions={actions}
      actionHandlers={{
        removeFromCollection: removeSelected,
        tableFilters: () =>
          setOpenPopup((current) =>
            current === "tableFilters" ? null : "tableFilters",
          ),
        clearFilters: clearColumnFilters,
      }}
      openPopover={openPopup}
      onClosePopover={() => setOpenPopup(null)}
      isActionDisabled={(action) => {
        if (action.id === "removeFromCollection")
          return !canRemove || loading || !selectedIds.length;
        if (action.id === "clearFilters")
          return Object.keys(columnFilters).length === 0;
        return false;
      }}
      renderActionPopover={(action) =>
        action.id === "tableFilters" && openPopup === "tableFilters" ? (
          <AnchoredPopover>
            <ColumnVisibilityPanel columns={columnDefs} />
          </AnchoredPopover>
        ) : null
      }
    />
  );
}
