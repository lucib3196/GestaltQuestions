import { Crown, Eye, Pencil, ShieldCheck } from "lucide-react";

import type { AccessLevel, ResourceType } from "../types";
import { accessDescriptions, accessLabels } from "./accessLevels";

const icons = { view: Eye, edit: Pencil, full: ShieldCheck, owner: Crown };

export function AccessBadge({
  level,
  resourceType = "question",
}: {
  level: AccessLevel;
  resourceType?: ResourceType;
}) {
  const Icon = icons[level];
  const description = accessDescriptions[resourceType][level];
  return (
    <span
      title={description}
      aria-label={`${accessLabels[level]}: ${description}`}
      className="inline-flex items-center gap-1.5 rounded-md border border-border bg-surface-secondary p-2 text-xs font-semibold text-text"
    >
      <Icon className="size-3.5" aria-hidden="true" />
      {accessLabels[level]}
    </span>
  );
}
export default AccessBadge;
