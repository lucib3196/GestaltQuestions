import type { AccessLevel, ShareableAccessLevel } from "../../access/types";

export type QuestionAccessSource = "direct" | "collection";

export type AccessChangeOutcome =
  | "unchanged"
  | "reduced"
  | "increased"
  | "public_only"
  | "none";

export type CollectionPathRead = {
  id: string;
  title: string;
  level: AccessLevel;
};

export type QuestionCollaboratorRead = {
  user_id: string;
  name: string;
  direct: AccessLevel | null;
  effective: AccessLevel;
  source: QuestionAccessSource;
  source_restricted: boolean;
  paths: CollectionPathRead[];
};

export type QuestionAccessRead = {
  owner_user_id: string;
  published: boolean;
  direct_count: number;
  people: QuestionCollaboratorRead[];
};

export type MyQuestionAccessRead = {
  direct: AccessLevel | null;
  effective: AccessLevel;
  source: QuestionAccessSource | "owner";
  published: boolean;
  paths: CollectionPathRead[];
};

export type QuestionSharePreviewRequest = {
  target_user_id: string;
  proposed_direct: ShareableAccessLevel | null;
};

export type QuestionSharePreviewRead = {
  direct: AccessLevel;
  proposed_direct: AccessLevel | null;
  before: AccessLevel;
  after: AccessLevel | null;
  before_source: QuestionAccessSource;
  after_source: QuestionAccessSource | null;
  effective_changed: boolean;
  published: boolean;
  outcome: AccessChangeOutcome;
  source_restricted: boolean;
  remaining: CollectionPathRead[];
};
