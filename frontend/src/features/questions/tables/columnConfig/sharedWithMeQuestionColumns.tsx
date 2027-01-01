import {
  QuestionAccessLevelCell,
  QuestionGrantedByCell,
  QuestionGrantedToCell,
  QuestionSharedAtCell,
  QuestionSharedThroughCell,
} from "../components/cells";
import { createQuestionTableColumns } from "./baseQuestionColumns";
import type { QuestionTableColumn, SharedQuestionTableSchema } from "./types";

const sharedWithMeQuestionColumnRegistry = {
  access_levels: {
    key: "access_levels",
    label: "Your role",
    render: (row) => <QuestionAccessLevelCell row={row} />,
    defaultVisible: true,
  },
  access: {
    key: "access",
    label: "Shared through",
    render: (row) => <QuestionSharedThroughCell row={row} />,
    defaultVisible: true,
  },
  granted_to_emails: {
    key: "granted_to_emails",
    label: "Shared with",
    render: (row) => <QuestionGrantedToCell row={row} />,
  },
  granted_by_email: {
    key: "granted_by_email",
    label: "Shared by",
    render: (row) => <QuestionGrantedByCell row={row} />,
  },
  shared_at: {
    key: "shared_at",
    label: "Shared on",
    render: (row) => <QuestionSharedAtCell row={row} />,
  },
} satisfies Record<string, QuestionTableColumn<SharedQuestionTableSchema>>;

export function createSharedWithMeQuestionTableColumns(): QuestionTableColumn<SharedQuestionTableSchema>[] {
  return [
    ...createQuestionTableColumns<SharedQuestionTableSchema>(),
    sharedWithMeQuestionColumnRegistry.access_levels,
    sharedWithMeQuestionColumnRegistry.access,
    sharedWithMeQuestionColumnRegistry.granted_to_emails,
    sharedWithMeQuestionColumnRegistry.granted_by_email,
    sharedWithMeQuestionColumnRegistry.shared_at,
  ];
}
