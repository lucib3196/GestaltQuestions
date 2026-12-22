import type { TableSchema } from "../../../../shared/table";
import type { TableConfig } from "../../../../shared/table/config/types";
import {
  createBaseQuestionTableColumns,
  useCollectionQuestionRows,
} from "../../../questions/tables";
import type {
  CollectionQuestionSearch,
  QuestionTableRowBase,
} from "../../../questions/tables/api";

export type CollectionQuestionSchema = TableSchema<
  QuestionTableRowBase,
  "select",
  CollectionQuestionSearch
>;

export const collectionQuestionTableConfig: TableConfig<CollectionQuestionSchema> =
  {
    persistKey: "collection-questions:v1",
    createColumnDefs: createBaseQuestionTableColumns,
    getRowId: (row) => row.question_id,
    useRows: useCollectionQuestionRows,
  };
