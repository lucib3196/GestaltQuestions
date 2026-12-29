import type { TableColumn, TableSchema } from "../../../../shared/table";
import type {
  OwnedQuestionSearch,
  PublishedQuestionRow,
  PublishedQuestionSearch,
  QuestionTableRowBase,
  QuestionTableSearchParams,
  SharedByMeQuestionTableRow,
  SharedQuestionTableRow,
} from "../api";

export type QuestionTableVirtualKey = "select";

export type QuestionTableBaseSchema = TableSchema<
  QuestionTableRowBase,
  QuestionTableVirtualKey,
  QuestionTableSearchParams
>;

export type PublishedQuestionTableSchema = TableSchema<
  PublishedQuestionRow,
  QuestionTableVirtualKey,
  PublishedQuestionSearch
>;

export type SharedQuestionTableSchema = TableSchema<
  SharedQuestionTableRow,
  QuestionTableVirtualKey,
  QuestionTableSearchParams
>;

export type SharedByMeQuestionTableSchema = TableSchema<
  SharedByMeQuestionTableRow,
  QuestionTableVirtualKey,
  QuestionTableSearchParams
>;

export type QuestionTableColumn<
  Schema extends TableSchema = QuestionTableBaseSchema,
> = TableColumn<Schema>;

export type OwnedQuestionTableSchema = TableSchema<
  QuestionTableRowBase,
  QuestionTableVirtualKey,
  OwnedQuestionSearch
>;
