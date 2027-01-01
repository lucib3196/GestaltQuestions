import type { AccessLevel, ResourceType, ShareableAccessLevel } from "../types";

export const editableAccessLevels = [
  "view",
  "edit",
  "full",
] as const satisfies readonly ShareableAccessLevel[];

export const accessLabels = {
  view: "Viewer",
  edit: "Editor",
  full: "Full access",
  owner: "Owner",
} satisfies Record<AccessLevel, string>;

export const accessDescriptions = {
  question: {
    view: "View, run, read source and download",
    edit: "Edit content, files and details, and publish",
    full: "Also delete the original question",
    owner: "Manage sharing",
  },
  collection: {
    view: "View the collection and eligible questions",
    edit: "Add or remove question links and edit eligible questions",
    full: "Also edit collection details, publish and create child collections",
    owner: "Manage sharing and delete the collection",
  },
} satisfies Record<ResourceType, Record<AccessLevel, string>>;

export function accessLabel(value: string) {
  return Object.hasOwn(accessLabels, value)
    ? accessLabels[value as AccessLevel]
    : value;
}
