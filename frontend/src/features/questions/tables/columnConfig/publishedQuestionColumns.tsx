import { AllowedInstitutions, type ValidInstitutions } from "../../../auth";
import {
  QuestionCreatedByCell,
  QuestionInstitutionCell,
} from "../components/cells";
import {
  createQuestionTableColumns,
  type QuestionTableColumnId,
} from "./baseQuestionColumns";
import { INSTITUTION_OPTIONS } from "./filterOptions";
import type {
  PublishedQuestionTableSchema,
  QuestionTableColumn,
} from "./types";

const PUBLISHED_QUESTION_COLUMN_IDS = [
  "select",
  "title",
  "isAdaptive",
  "ai_generated",
  "status",
  "topics",
  "question_type",
  "available_runtimes",
  "created_at",
] as const satisfies readonly QuestionTableColumnId[];

const publishedQuestionColumnRegistry = {
  institution: {
    key: "institution",
    label: "Institution",
    render: (row) => <QuestionInstitutionCell row={row} />,
    filter: {
      kind: "select",
      label: "Filter institution",
      options: INSTITUTION_OPTIONS,
      toQuery: (value) => ({
        institution: AllowedInstitutions.includes(value as ValidInstitutions)
          ? (value as ValidInstitutions)
          : null,
      }),
    },
  },
  created_by_email: {
    key: "created_by_email",
    label: "Created By",
    render: (row) => <QuestionCreatedByCell row={row} />,
    filter: {
      kind: "text",
      label: "Filter by email",
      toQuery: (value) => ({
        created_by_email:
          typeof value === "string" && value.trim() ? value.trim() : null,
      }),
    },
  },
} satisfies Record<string, QuestionTableColumn<PublishedQuestionTableSchema>>;

export function createPublishedQuestionTableColumns(): QuestionTableColumn<PublishedQuestionTableSchema>[] {
  return [
    ...createQuestionTableColumns<PublishedQuestionTableSchema>(
      PUBLISHED_QUESTION_COLUMN_IDS,
      {
        status: { filter: undefined },
      },
    ),
    publishedQuestionColumnRegistry.institution,
    publishedQuestionColumnRegistry.created_by_email,
  ];
}
