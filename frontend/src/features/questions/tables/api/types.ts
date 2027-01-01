import type { ShareableAccessLevel } from "../../../access/types";
import type { ValidInstitutions } from "../../../auth";
import type { QuestionStatus, QuestionType } from "../../api";
import type {
  CollectionPathRead,
  QuestionAccessSource,
} from "../../api/questionAccessTypes";
import type { QuestionRuntimeLanguage } from "../../runtime";

export type { QuestionType };

export type QuestionTableSearchParams = {
  question_id?: string | null;
  question_ids?: string[] | null;
  search?: string | null;
  status?: QuestionStatus | null;
  qtype?: QuestionType | QuestionType[] | null;
  topic?: string | null;
  language?: QuestionRuntimeLanguage | QuestionRuntimeLanguage[] | null;
  isAdaptive?: boolean | null;
  ai_generated?: boolean | null;
  limit?: number;
  offset?: number;
};

export type OwnedQuestionSearch = QuestionTableSearchParams & {
  collection_id?: string | null;
};

export type CollectionQuestionSearch = QuestionTableSearchParams & {
  collection_id: string;
};

export type PublishedQuestionSearch = QuestionTableSearchParams & {
  institution?: ValidInstitutions | null;
  created_by_email?: string | null;
};

export type QuestionTableRowBase = {
  question_id: string;
  title: string | null;
  isAdaptive: boolean;
  ai_generated: boolean | null;
  status: QuestionStatus | string;
  topics: (string | null)[] | null;
  question_type: (QuestionType | null)[] | null;
  available_runtimes: (QuestionRuntimeLanguage | null)[] | null;
  created_at: string | null;
  updated_at: string | null;
};

export type SharedQuestionTableRow = QuestionTableRowBase & {
  access: {
    direct: ShareableAccessLevel | null;
    effective: ShareableAccessLevel;
    source: QuestionAccessSource;
    paths: CollectionPathRead[];
  };
  access_levels: string[];
  granted_by_email: string | null;
  granted_to_emails: string[];
  shared_at: string | null;
};

export type SharedByMeQuestionTableRow = QuestionTableRowBase & {
  access_levels: string[];
  granted_by_email: string | null;
  granted_to_emails: (string | null)[];
  member_ids: (string | null)[];
  shared_at: string | null;
};

export type PublishedQuestionRow = QuestionTableRowBase & {
  user_id: string | null;
  institution: string | null;
  created_by_email: string | null;
};
