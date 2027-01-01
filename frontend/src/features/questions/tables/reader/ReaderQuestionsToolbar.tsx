import { useState } from "react";

import { AnchoredPopover } from "../../../../shared/components/AnchoredPopover";
import { ColumnVisibilityPanel } from "../../../../shared/table";
import { useTableBaseContext } from "../../../../shared/table/state";
import { useAuth } from "../../../auth";
import {
  getQuestionBookmarkActionLabel,
  useQuestionBookmarks,
} from "../../bookmarks/questionBookmarksContext";
import { LibraryActions } from "../../library/toolbar/LibraryActions";
import { QuestionTableToolbar } from "../toolbar/QuestionTableToolbar";
import {
  type ReaderQuestionsToolbarActionId,
  readerQuestionsToolbarActions,
} from "./config/readerQuestionsToolbarConfig";
import { useReaderQuestionsToolbarActions } from "./hooks/useReaderQuestionsToolbarActions";

export function ReaderQuestionsToolbar({
  library = false,
}: {
  library?: boolean;
}) {
  const { user } = useAuth();
  const [openPopover, setOpenPopover] =
    useState<ReaderQuestionsToolbarActionId | null>(null);
  const selectedQuestionIds = useTableBaseContext((s) => s.selectedIds);
  const columnDefs = useTableBaseContext((s) => s.columnDefs);
  const columnFilters = useTableBaseContext((s) => s.columnFilters);
  const {
    bookmarkedQuestionIds,
    loading: bookmarksLoading,
    pendingQuestionIds,
  } = useQuestionBookmarks();
  const { actionHandlers } = useReaderQuestionsToolbarActions(
    selectedQuestionIds,
    (id) => setOpenPopover((current) => (current === id ? null : id)),
  );

  const actions = readerQuestionsToolbarActions.map((action) =>
    action.id === "bookmark"
      ? {
          ...action,
          visible: Boolean(user),
          label: getQuestionBookmarkActionLabel(
            selectedQuestionIds,
            bookmarkedQuestionIds,
          ),
        }
      : action,
  );
  const bookmarkDisabled =
    bookmarksLoading ||
    selectedQuestionIds.some((id) => pendingQuestionIds.has(id));
  if (library)
    return (
      <LibraryActions
        actions={actions}
        actionHandlers={actionHandlers}
        isActionDisabled={() => bookmarkDisabled}
      />
    );

  return (
    <div className="rounded-lg border border-border bg-surface p-4 shadow-soft">
      <QuestionTableToolbar
        actionHandlers={actionHandlers}
        actions={actions}
        openPopover={openPopover}
        onClosePopover={() => setOpenPopover(null)}
        isActionDisabled={(action) =>
          Boolean(action.requiresSelection && !selectedQuestionIds.length) ||
          (action.id === "bookmark" && bookmarkDisabled) ||
          (action.id === "clearFilters" &&
            Object.keys(columnFilters).length === 0)
        }
        renderActionPopover={(action) => {
          if (openPopover === "tableFilters" && action.id === "tableFilters") {
            return (
              <AnchoredPopover>
                <ColumnVisibilityPanel columns={columnDefs} />
              </AnchoredPopover>
            );
          }
        }}
      />
    </div>
  );
}
