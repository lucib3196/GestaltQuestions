import {
  QuestionAccessLevelCell,
  QuestionGrantedByCell,
  QuestionGrantedToCell,
  QuestionSharedAtCell,
} from "../components/cells";
import {
  BASE_QUESTION_COLUMN_IDS,
  createQuestionTableColumns,
} from "./baseQuestionColumns";
import type { QuestionTableColumn, SharedQuestionTableSchema } from "./types";

const sharedWithMeQuestionColumnRegistry = {
  access_levels: {
    key: "access_levels",
    label: "Access",
    render: (row) => <QuestionAccessLevelCell row={row} />,
    defaultVisible: true,
  },
  granted_to_emails: {
    key: "granted_to_emails",
    label: "Shared With",
    render: (row) => <QuestionGrantedToCell row={row} />,
  },
  granted_by_email: {
    key: "granted_by_email",
    label: "Shared By",
    render: (row) => <QuestionGrantedByCell row={row} />,
  },
  shared_at: {
    key: "shared_at",
    label: "Shared",
    render: (row) => <QuestionSharedAtCell row={row} />,
  },
} satisfies Record<string, QuestionTableColumn<SharedQuestionTableSchema>>;

export function createSharedWithMeQuestionTableColumns(): QuestionTableColumn<SharedQuestionTableSchema>[] {
  return [
    ...createQuestionTableColumns<SharedQuestionTableSchema>(
      BASE_QUESTION_COLUMN_IDS,
    ),
    sharedWithMeQuestionColumnRegistry.access_levels,
    sharedWithMeQuestionColumnRegistry.granted_to_emails,
    sharedWithMeQuestionColumnRegistry.granted_by_email,
    sharedWithMeQuestionColumnRegistry.shared_at,
  ];
}
