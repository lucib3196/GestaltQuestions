import { FaBookmark, FaFilter, FaTimesCircle } from "react-icons/fa";

import type { ToolBarActionConfig } from "../../../../../shared/toolbar/types";

export const readerQuestionsToolbarActions = [
  {
    id: "bookmark",
    label: "Bookmark",
    icon: FaBookmark,
    requiresSelection: true,
    placement: "primary",
    visible: true,
  },
  {
    id: "tableFilters",
    label: "Filters",
    icon: FaFilter,
    placement: "primary",
    visible: true,
    className: "ml-auto",
  },
  {
    id: "clearFilters",
    label: "Clear filters",
    icon: FaTimesCircle,
    placement: "primary",
    visible: true,
  },
] as const satisfies readonly ToolBarActionConfig[];

export type ReaderQuestionsToolbarActionId =
  (typeof readerQuestionsToolbarActions)[number]["id"];
