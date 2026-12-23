import { expect, test } from "vitest";

import { answersMatch } from "../src/features/questions/engine/answers/comparison";

test("choice and matching order is irrelevant but membership and multiplicity matter", () => {
  const selected = ["b", "a"];
  expect(answersMatch(selected, ["a", "b"], "unordered")).toBe(true);
  expect(selected).toEqual(["b", "a"]);
  expect(answersMatch(["b:2", "a:1"], ["a:1", "b:2"], "unordered")).toBe(true);
  expect(answersMatch(["a:2", "b:1"], ["a:1", "b:2"], "unordered")).toBe(false);
  expect(answersMatch(["a", "a"], ["a", "b"], "unordered")).toBe(false);
  expect(answersMatch(["a, b"], ["a", "b"], "unordered")).toBe(false);
});

test("Parsons order and all selected steps count", () => {
  expect(answersMatch(["b", "a"], ["a", "b"], "ordered")).toBe(false);
  expect(answersMatch(["a", "b", "x"], ["a", "b"], "ordered")).toBe(false);
  expect(answersMatch(["a", "b"], ["a", "b"], "ordered")).toBe(true);
});

test("only symbolic answers use symbolic equivalence", () => {
  expect(answersMatch("x+x", "2*x", "symbolic")).toBe(true);
  expect(answersMatch("x+x", "2*x", "choice")).toBe(false);
  expect(answersMatch("(", "2*x", "symbolic")).toBe(false);
  expect(answersMatch("2.00", 2, "number")).toBe(true);
  expect(answersMatch("", 0, "number")).toBe(false);
  expect(answersMatch(null, null)).toBe(false);
});
