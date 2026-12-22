import { createStore } from "zustand";

import type {
  QuestionAnswerMap,
  QuestionRunResponse,
  QuestionValue,
} from "../../../services/QuestionRuntime/types";
import type { AnswerKind } from "../answers/types";

export type QuestionInstanceState = {
  runtime: QuestionRunResponse | null;
  runRevision: number;
  status: "local" | "loading" | "ready" | "error";
  executionError: string | null;
  userAnswers: QuestionAnswerMap;
  correctAnswers: QuestionAnswerMap;
  answerKinds: Record<string, AnswerKind>;
  hasSubmitted: boolean;
  showSolution: boolean;
};

// eslint-disable-next-line no-unused-vars
type Action<Args extends unknown[] = []> = (...args: Args) => void;

export type QuestionInstanceActions = {
  requestRun: Action;
  startRun: Action;
  commitRun: Action<[bundle: QuestionRunResponse]>;
  failRun: Action<[message: string]>;
  setUserAnswers: Action<
    [name: string, value: QuestionValue, kind: AnswerKind]
  >;
  setCorrectAnswer: Action<[name: string, value: QuestionValue]>;
  resetAnswers: Action;
  submitAnswers: Action;
  setShowSolution: Action;
};

export type QuestionInstanceStore = QuestionInstanceState &
  QuestionInstanceActions;

function areQuestionValuesEqual(
  left: QuestionValue | undefined,
  right: QuestionValue,
): boolean {
  if (Array.isArray(left) && Array.isArray(right)) {
    return (
      left.length === right.length &&
      left.every((value, index) => value === right[index])
    );
  }

  return left === right;
}

function freshAttempt() {
  return {
    userAnswers: {},
    answerKinds: {},
    hasSubmitted: false,
    showSolution: false,
  };
}

export function createQuestionInstanceStore(
  preLoaded?: Partial<QuestionInstanceState>,
) {
  return createStore<QuestionInstanceStore>()((set) => ({
    ...freshAttempt(),
    runtime: null,
    correctAnswers: preLoaded?.runtime?.quiz_data?.correct_answers ?? {},
    status: "local",
    executionError: null,
    runRevision: 0,
    ...preLoaded,

    requestRun: () =>
      set((state) => ({
        runRevision: state.runRevision + 1,
        status: "loading",
        executionError: null,
      })),
    startRun: () => set({ status: "loading", executionError: null }),
    failRun: (message) => set({ status: "error", executionError: message }),
    // A failed or superseded request must not clear the last attempt.
    commitRun: (runtime) =>
      set({
        ...freshAttempt(),
        runtime,
        correctAnswers: runtime.quiz_data?.correct_answers ?? {},
        status: "ready",
        executionError: null,
      }),
    setCorrectAnswer: (name, value) =>
      set((state) =>
        areQuestionValuesEqual(state.correctAnswers[name], value)
          ? state
          : { correctAnswers: { ...state.correctAnswers, [name]: value } },
      ),
    setUserAnswers: (name, value, kind) =>
      set((state) => {
        if (
          state.hasSubmitted ||
          (state.answerKinds[name] === kind &&
            areQuestionValuesEqual(state.userAnswers[name], value))
        )
          return state;
        return {
          userAnswers: { ...state.userAnswers, [name]: value },
          answerKinds:
            state.answerKinds[name] === kind
              ? state.answerKinds
              : { ...state.answerKinds, [name]: kind },
        };
      }),
    resetAnswers: () => set(freshAttempt()),
    submitAnswers: () => set({ hasSubmitted: true }),
    setShowSolution: () =>
      set((state) => ({ showSolution: !state.showSolution })),
  }));
}
