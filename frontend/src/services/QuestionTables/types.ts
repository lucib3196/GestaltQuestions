import type { ValidInstitutions } from "../Auth";
import type { QuestionRuntimeLanguage } from "../QuestionRuntime";
import type { QuestionStatus, QuestionType } from "../Questions";

export type { QuestionType };

export type QuestionTableSearchParamsBase = {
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

export type QuestionTableSearchParams = QuestionTableSearchParamsBase & {
  institution?: ValidInstitutions | null;
  created_by_email?: string | null;
  published?: boolean | null;
  collection_id?: string | null;
  collection_title?: string | null;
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
  access_levels: string[];
  granted_by_email: string | null;
  granted_to_emails: string[];
  granted_to_email?: string | null;
  shared_at: string;
};

export type SharedByMeQuestionTableRow = QuestionTableRowBase & {
  access_levels: string[];
  granted_by_email: string | null;
  granted_to_emails: string[];
  member_ids: string[];
  shared_at: string;
};

export type QuestionTableRow = QuestionTableRowBase & {
  user_id: string | null;
  developer_profile_id: string;
  title: string;
  institution_id: string;
  institution: string | ValidInstitutions | null;
  created_by_email: string | null;
  question_type: (QuestionType | string | null)[];
  available_runtimes: (QuestionRuntimeLanguage | string)[];
  collection_id: string | null;
  collection_title: string | null;
};
