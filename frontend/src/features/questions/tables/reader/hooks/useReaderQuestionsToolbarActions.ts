import { useTableBaseContext } from "../../../../../shared/table";
import {
  toggleSelectedQuestionBookmarks,
  useQuestionBookmarks,
} from "../../../bookmarks/questionBookmarksContext";
import type { ReaderQuestionsToolbarActionId } from "../config/readerQuestionsToolbarConfig";

export function useReaderQuestionsToolbarActions(
  selectedIds: string[],
  onOpenPopover: (id: ReaderQuestionsToolbarActionId) => void,
) {
  const refreshRows = useTableBaseContext((s) => s.refreshRows);
  const clearSelectedIds = useTableBaseContext((s) => s.clearSelectedIds);
  const clearColumnFilters = useTableBaseContext((s) => s.clearColumnFilters);
  const { bookmarkedQuestionIds, toggleBookmark } = useQuestionBookmarks();

  const actionHandlers: Record<ReaderQuestionsToolbarActionId, () => void> = {
    bookmark: async () => {
      await toggleSelectedQuestionBookmarks(
        selectedIds,
        bookmarkedQuestionIds,
        toggleBookmark,
      );
      clearSelectedIds();
      refreshRows();
    },
    tableFilters: () => {
      onOpenPopover("tableFilters");
    },
    clearFilters: () => {
      clearColumnFilters();
    },
  };

  return { actionHandlers };
}
