import type { WorkspaceSection } from "./types";

export const WORKSPACE_SIDEBAR_OPTIONS = [
  {
    id: "questions",
    label: "Questions",
    to: "/question_builder/questions",
  },
  {
    id: "collections",
    label: "Collections",
    to: "/question_builder/collections",
  },
] as const satisfies readonly {
  id: WorkspaceSection;
  label: string;
  to: string;
}[];
