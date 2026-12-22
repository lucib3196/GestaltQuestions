import type { AccessLevel } from "./types";

const ACCESS_RANK: Record<AccessLevel, number> = {
  view: 1,
  edit: 2,
  full: 3,
  owner: 4,
};

export function hasAtLeast(level: AccessLevel, required: AccessLevel) {
  return ACCESS_RANK[level] >= ACCESS_RANK[required];
}
