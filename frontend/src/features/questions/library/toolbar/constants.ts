import { BsCollectionFill } from "react-icons/bs";
import {
  FaBookmark,
  FaDownload,
  FaFilter,
  FaTimesCircle,
} from "react-icons/fa";
import { MdDelete, MdRemoveCircle } from "react-icons/md";

import type { ToolBarActionConfig } from "../../../../shared/toolbar/types";

export const QUESTION_LIBRARY_TOOLBAR_ACTION_CONFIGS = {
  bookmark: {
    id: "bookmark",
    label: "Bookmark",
    icon: FaBookmark,
    requiresSelection: true,
    placement: "primary",
    visible: true,
  },
  shareQuestion: {
    id: "shareQuestion",
    label: "Share Question",
    requiresSelection: true,
    placement: "primary",
    visible: true,
  },
  download: {
    id: "download",
    label: "Download",
    icon: FaDownload,
    requiresSelection: true,
    visible: true,
  },
  tableFilters: {
    id: "tableFilters",
    label: "Filters",
    icon: FaFilter,
    visible: true,
    className: "ml-auto",
  },
  clearFilters: {
    id: "clearFilters",
    label: "Clear filters",
    icon: FaTimesCircle,
    visible: true,
  },
  delete: {
    id: "delete",
    label: "Delete",
    icon: MdDelete,
    variant: "danger",
    requiresSelection: true,
    visible: true,
  },
  collections: {
    id: "collections",
    label: "Add to Collections",
    requiresSelection: true,
    icon: BsCollectionFill,
    visible: true,
  },
  removeFromCollection: {
    id: "removeFromCollection",
    label: "Remove from Collection",
    icon: MdRemoveCircle,
    variant: "danger",
    requiresSelection: true,
    visible: true,
  },
} as const satisfies Record<string, ToolBarActionConfig>;

export type QuestionLibraryToolbarActionId =
  keyof typeof QUESTION_LIBRARY_TOOLBAR_ACTION_CONFIGS;

type QuestionLibraryToolbarActionOverride<
  TId extends QuestionLibraryToolbarActionId,
> = Partial<Omit<ToolBarActionConfig<TId>, "id">>;

export function buildQuestionLibraryToolbarActions<
  TId extends QuestionLibraryToolbarActionId,
>(
  ids: readonly TId[],
  overrides: Partial<
    Record<TId, QuestionLibraryToolbarActionOverride<TId>>
  > = {},
) {
  return ids.map((id) => ({
    ...QUESTION_LIBRARY_TOOLBAR_ACTION_CONFIGS[id],
    ...overrides[id],
  })) as unknown as ToolBarActionConfig<TId>[];
}
