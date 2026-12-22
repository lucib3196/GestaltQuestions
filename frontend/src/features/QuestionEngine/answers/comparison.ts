import { parse, symbolicEqual } from "mathjs";

import type {
  QuestionAnswerMap,
  QuestionValue,
} from "../../../services/QuestionRuntime/types";
import type { AnswerKind } from "./types";

/** Compare values without using the formatting shown in the feedback table. */
export function answersMatch(
  submitted: QuestionValue,
  correct: QuestionValue,
  kind?: AnswerKind,
): boolean {
  if (submitted == null || correct == null) return false;
  if (Array.isArray(submitted) || Array.isArray(correct)) {
    if (
      !Array.isArray(submitted) ||
      !Array.isArray(correct) ||
      submitted.length !== correct.length
    )
      return false;
    const left = kind === "unordered" ? [...submitted].sort() : submitted;
    const right = kind === "unordered" ? [...correct].sort() : correct;
    return left.every((value, index) => value === right[index]);
  }

  const left = String(submitted);
  const right = String(correct);
  if (!left.trim() || !right.trim()) return false;
  if (kind === "number") {
    return Number.isFinite(Number(left)) && Number(left) === Number(right);
  }
  if (left === right) return true;
  if (kind !== "symbolic") return false;
  try {
    return symbolicEqual(parse(left), parse(right));
  } catch {
    return false;
  }
}

export function buildAnswerComparisonRows(
  correctAnswers: QuestionAnswerMap,
  responses: QuestionAnswerMap,
  kinds: Record<string, AnswerKind>,
) {
  return Object.entries(correctAnswers).map(([key, correct]) => {
    const submitted = Object.hasOwn(responses, key) ? responses[key] : null;
    return {
      key,
      correct,
      submitted,
      isMatch: answersMatch(submitted, correct, kinds[key]),
    };
  });
}
