import { useTableBaseContext } from "../../../../../shared/table";
import {
  toggleSelectedQuestionBookmarks,
  useQuestionBookmarks,
} from "../../../bookmarks/questionBookmarksContext";
import { useDeleteQuestion, useDownloadQuestions } from "../../../hooks";
import type { ManageableQuestionsActionId } from "../config/manageableQuestionsToolbarConfig";

export function useManageableQuestionsToolbarActions(
  selectedIds: string[],
  onOpenPopUp: (val: ManageableQuestionsActionId) => void,
) {
  const clearSelectedIds = useTableBaseContext((s) => s.clearSelectedIds);
  const clearColumnFilters = useTableBaseContext((s) => s.clearColumnFilters);
  const refreshRows = useTableBaseContext((s) => s.refreshRows);

  const { downloadQuestions } = useDownloadQuestions();
  const { deleteQuestion } = useDeleteQuestion();
  const { bookmarkedQuestionIds, toggleBookmark } = useQuestionBookmarks();

  const actionHandlers: Record<ManageableQuestionsActionId, () => void> = {
    bookmark: async () => {
      await toggleSelectedQuestionBookmarks(
        selectedIds,
        bookmarkedQuestionIds,
        toggleBookmark,
      );
    },
    shareQuestion: async () => {
      onOpenPopUp("shareQuestion");
    },
    download: async () => {
      await downloadQuestions(selectedIds);
      clearSelectedIds();
    },
    delete: async () => {
      await deleteQuestion(selectedIds);
      refreshRows();
      clearSelectedIds();
    },
    tableFilters: async () => {
      onOpenPopUp("tableFilters");
    },
    clearFilters: () => {
      clearColumnFilters();
    },
    collections: async () => {
      onOpenPopUp("collections");
    },
  };

  return {
    actionHandlers,
  };
}
