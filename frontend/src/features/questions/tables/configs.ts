import type { TableConfig } from "../../../shared/table/config/types";
import type { QuestionTableRowBase } from "./api";
import {
  createQuestionTableColumns,
  createPublishedQuestionTableColumns,
  createSharedByMeQuestionTableColumns,
  createSharedWithMeQuestionTableColumns,
  type OwnedQuestionTableSchema,
  type PublishedQuestionTableSchema,
  type QuestionTableBaseSchema,
  type SharedByMeQuestionTableSchema,
  type SharedQuestionTableSchema,
} from "./columnConfig";
import {
  useBookmarkedQuestionsTableRows,
  useOwnedQuestionRows,
  usePublishedQuestionsTableRows,
  useSharedByMeQuestionTableRows,
  useSharedWithMeQuestionTableRows,
} from "./hooks";

const getRowId = (row: QuestionTableRowBase) => row.question_id;

export const ownedQuestions: TableConfig<OwnedQuestionTableSchema> = {
  persistKey: "personal-question-table-settings",
  createColumnDefs: () => createQuestionTableColumns(),
  getRowId,
  useRows: useOwnedQuestionRows,
};

export const publishedQuestions: TableConfig<PublishedQuestionTableSchema> = {
  persistKey: "published-question-table-settings",
  createColumnDefs: createPublishedQuestionTableColumns,
  getRowId,
  useRows: usePublishedQuestionsTableRows,
};

export const sharedWithMe: TableConfig<SharedQuestionTableSchema> = {
  persistKey: "shared-with-me-question-table-settings",
  createColumnDefs: createSharedWithMeQuestionTableColumns,
  getRowId,
  useRows: useSharedWithMeQuestionTableRows,
};

export const sharedByMe: TableConfig<SharedByMeQuestionTableSchema> = {
  persistKey: "shared-by-me-question-table-settings-v2",
  createColumnDefs: createSharedByMeQuestionTableColumns,
  getRowId,
  useRows: useSharedByMeQuestionTableRows,
};

export const bookmarkedQuestions: TableConfig<QuestionTableBaseSchema> = {
  // Keep saved table preferences from before the workspace rename.
  persistKey: "developer-bookmarked-question-table-settings",
  createColumnDefs: () => createQuestionTableColumns(),
  getRowId,
  useRows: useBookmarkedQuestionsTableRows,
};
