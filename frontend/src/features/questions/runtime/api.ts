import { type GenericAbortSignal, isAxiosError } from "axios";

import api, { authHeaders } from "../../../shared/api/client";
import type {
  QuestionRunResponse,
  QuestionRuntimeDefinition,
  QuestionRuntimeLanguage,
  QuestionRuntimeResponse,
  QuestionRuntimeSettings,
} from "./types";

type RuntimeErrorDetail = {
  status_code?: number;
  message?: string;
  execution_error?:
    | string
    | {
        message?: string;
        error_code?: string;
        exit_code?: number | null;
      };
};

function getRuntimeErrorMessage(error: unknown): string {
  if (!isAxiosError(error)) {
    return error instanceof Error ? error.message : String(error);
  }

  const detail = error.response?.data?.detail as
    | RuntimeErrorDetail
    | string
    | undefined;

  if (typeof detail === "string") {
    return detail;
  }

  const executionError = detail?.execution_error;

  if (typeof executionError === "string") {
    return executionError;
  }

  if (executionError?.message) {
    return executionError.message;
  }

  if (detail?.message) {
    return detail.message;
  }

  return error.message;
}

/** Preserve HTTP status and backend details for runtime failures. */
export class QuestionRuntimeApiError extends Error {
  readonly status: number | undefined;
  readonly detail: unknown;

  /** Retain the original response while exposing a readable message. */
  constructor(error: unknown) {
    super(getRuntimeErrorMessage(error));
    this.name = "QuestionRuntimeApiError";
    this.status = isAxiosError(error) ? error.response?.status : undefined;
    this.detail = isAxiosError(error)
      ? error.response?.data?.detail
      : undefined;
  }
}

/** Unwrap runtime responses and normalize their failures. */
async function runtimeRequest<T>(request: Promise<{ data: T }>): Promise<T> {
  try {
    return (await request).data;
  } catch (error) {
    throw new QuestionRuntimeApiError(error);
  }
}

/** Execute saved questions and manage runtime configurations. */
export default class QuestionRuntimeApi {
  /** Execute a published question without requiring a user token. */
  static async runPublicQuestion(
    qid: string,
    language: QuestionRuntimeLanguage | null = null,
    signal?: GenericAbortSignal,
  ): Promise<QuestionRunResponse> {
    return runtimeRequest(
      api.post<QuestionRunResponse>(
        `/public${this.runtimeBase(qid)}/execute`,
        undefined,
        {
          params: language === null ? undefined : { language },
          signal,
        },
      ),
    );
  }

  /** List enabled runtimes for a published question without a user token. */
  static async listPublicRuntimes(
    qid: string,
    signal?: GenericAbortSignal,
  ): Promise<QuestionRuntimeResponse[]> {
    return runtimeRequest(
      api.get<QuestionRuntimeResponse[]>(`/public${this.runtimeBase(qid)}/`, {
        signal,
      }),
    );
  }

  /** Execute an override or omit language to use the backend default. */
  static async runQuestion(
    token: string,
    qid: string,
    language: QuestionRuntimeLanguage | null = null,
    signal?: GenericAbortSignal,
  ): Promise<QuestionRunResponse> {
    return runtimeRequest(
      api.post<QuestionRunResponse>(
        `${this.runtimeBase(qid)}/execute`,
        undefined,
        {
          headers: authHeaders(token),
          params: language === null ? undefined : { language },
          signal,
        },
      ),
    );
  }

  /** List configurations, including disabled definitions unless requested otherwise. */
  static async listRuntimes(
    token: string,
    qid: string,
    includeDisabled = true,
    signal?: GenericAbortSignal,
  ): Promise<QuestionRuntimeResponse[]> {
    return runtimeRequest(
      api.get<QuestionRuntimeResponse[]>(`${this.runtimeBase(qid)}/`, {
        headers: authHeaders(token),
        params: { include_disabled: includeDisabled },
        signal,
      }),
    );
  }

  /** Change the saved default without modifying generator settings. */
  static async setDefaultRuntime(
    token: string,
    qid: string,
    language: QuestionRuntimeLanguage,
  ): Promise<QuestionRuntimeResponse[]> {
    return runtimeRequest(
      api.put<QuestionRuntimeResponse[]>(
        `${this.runtimeBase(qid)}/${language}/default`,
        undefined,
        { headers: authHeaders(token) },
      ),
    );
  }

  /** Save one manual generator configuration. */
  static async configureRuntime(
    token: string,
    qid: string,
    language: QuestionRuntimeLanguage,
    settings: QuestionRuntimeSettings,
  ): Promise<QuestionRuntimeResponse[]> {
    return runtimeRequest(
      api.put<QuestionRuntimeResponse[]>(
        `${this.runtimeBase(qid)}/${language}`,
        settings,
        { headers: authHeaders(token) },
      ),
    );
  }

  /** Restore the conventional entry for one language. */
  static async resetRuntime(
    token: string,
    qid: string,
    language: QuestionRuntimeLanguage,
  ): Promise<QuestionRuntimeResponse[]> {
    return runtimeRequest(
      api.post<QuestionRuntimeResponse[]>(
        `${this.runtimeBase(qid)}/${language}/reset`,
        undefined,
        { headers: authHeaders(token) },
      ),
    );
  }

  /** Replace the entire set; omitted languages are removed and [] clears it. */
  static async setRuntimes(
    token: string,
    qid: string,
    definitions: QuestionRuntimeDefinition[],
  ): Promise<QuestionRuntimeResponse[]> {
    return runtimeRequest(
      api.put<QuestionRuntimeResponse[]>(
        `${this.runtimeBase(qid)}/`,
        definitions,
        { headers: authHeaders(token) },
      ),
    );
  }

  /** Reconcile saved files, preserving manual definitions by default. */
  static async syncRuntimesFromFiles(
    token: string,
    qid: string,
    overwriteManual = false,
  ): Promise<QuestionRuntimeResponse[]> {
    return runtimeRequest(
      api.post<QuestionRuntimeResponse[]>(
        `${this.runtimeBase(qid)}/sync-from-files`,
        undefined,
        {
          headers: authHeaders(token),
          params: { overwrite_manual: overwriteManual },
        },
      ),
    );
  }

  /** Build the encoded question runtime path. */
  private static runtimeBase(qid: string) {
    return `/questions/${encodeURIComponent(qid)}/runtimes`;
  }
}
