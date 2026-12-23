import type {
  QuestionRunResponse,
  QuestionRuntimeLanguage,
  QuestionRuntimeResponse,
} from "../../runtime/types";

type Request<Args extends unknown[], T> = (...args: Args) => Promise<T>;

/** Each feature binds a question and its own credentials to these requests. */
export type QuestionSource = {
  list: Request<[signal: globalThis.AbortSignal], QuestionRuntimeResponse[]>;
  run: Request<
    [language: QuestionRuntimeLanguage | null, signal: globalThis.AbortSignal],
    QuestionRunResponse
  >;
};
