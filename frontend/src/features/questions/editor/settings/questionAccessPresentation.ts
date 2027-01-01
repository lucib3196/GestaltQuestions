import { accessLabels } from "../../../access/components/accessLevels";
import type { AccessLevel } from "../../../access/types";
import type { MyQuestionAccessRead } from "../../api";

const viewerActions = [
  "View and run this question",
  "Read and download its source files",
];

const editorActions = [
  ...viewerActions,
  "Edit its content, files and details",
  "Publish this question",
];

const fullAccessActions = [...editorActions, "Delete this question"];

export const questionRoleActions = {
  view: viewerActions,
  edit: editorActions,
  full: fullAccessActions,
  owner: [...fullAccessActions, "Manage who has access"],
} satisfies Record<AccessLevel, string[]>;

/** Explain how the developer received their current role. */
export function describeQuestionAccess(access: MyQuestionAccessRead): string {
  if (access.source === "owner") {
    return "You own this question and manage sharing.";
  }

  if (access.source === "direct") {
    if (access.effective === "full") {
      return "You have Full access to this question.";
    }
    const role = accessLabels[access.effective];
    const article = access.effective === "edit" ? "an" : "a";
    return `This question was shared with you as ${article} ${role}.`;
  }

  const collection = access.paths.find(
    (path) => path.level === access.effective,
  );
  const action = access.effective === "edit" ? "edit" : "view";
  if (!collection?.title) {
    return `You can ${action} this question through a collection.`;
  }

  return `You can ${action} this question through the ${collection.title} collection.`;
}
