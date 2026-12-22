import type { FC } from "react";

import {
  PLAnswer,
  type PLAnswerProps,
  PLDerivation,
  type PLDerivationProps,
  PLDerivationStep,
  type PLDerivationStepProps,
  PLFigure,
  type PLFigureProps,
  PLHint,
  type PLHintProps,
  PLMatch,
  PLMatchItem,
  type PLMatchItemProps,
  type PLMatchProps,
  PLMultipleChoice,
  type PLMultipleChoiceProps,
  PLNumberInput,
  PLNumberInputFixed,
  type PLNumberInputFixedProps,
  type PLNumberInputProps,
  type PLNumberInputVariant,
  PLParsonsSequential,
  type PLParsonsSequentialProps,
  PLQuestionPanel,
  type PLQuestionPanelProps,
  PLSolutionPanel,
  type PLSolutionPanelProps,
  PLSymbolicInput,
  type PLSymbolicInputProps,
} from "./components";

export type ValidComponents = keyof TagRegistry;

export type TagRegistry = {
  "pl-question-panel": PLQuestionPanelProps;
  "pl-number-input": PLNumberInputProps;
  "pl-number-input-fixed": PLNumberInputFixedProps;
  "pl-symbolic-input": PLSymbolicInputProps;
  "pl-figure": PLFigureProps;
  "pl-solution-panel": PLSolutionPanelProps;
  "pl-hint": PLHintProps;
  "pl-derivation-container": PLDerivationProps;
  "pl-derivation-step": PLDerivationStepProps;
  "pl-multiple-choice": PLMultipleChoiceProps;
  "pl-checkbox": PLMultipleChoiceProps;
  "pl-match": PLMatchProps;
  "pl-parsons-sequential": PLParsonsSequentialProps;
  "pl-item": PLMatchItemProps;
  "pl-answer": PLAnswerProps;
};

export const ComponentMap: { [K in ValidComponents]: FC<TagRegistry[K]> } = {
  "pl-question-panel": PLQuestionPanel,
  "pl-number-input": PLNumberInput,
  "pl-number-input-fixed": PLNumberInputFixed,
  "pl-symbolic-input": PLSymbolicInput,
  "pl-figure": PLFigure,
  "pl-solution-panel": PLSolutionPanel,
  "pl-hint": PLHint,
  "pl-derivation-container": PLDerivation,
  "pl-derivation-step": PLDerivationStep,
  "pl-multiple-choice": PLMultipleChoice,
  "pl-checkbox": PLMultipleChoice,
  "pl-match": PLMatch,
  "pl-parsons-sequential": PLParsonsSequential,
  "pl-item": PLMatchItem,
  "pl-answer": PLAnswer,
};

type RawAttributes = Record<string, string>;

function mapSvgContrast(
  value: string | undefined,
): PLFigureProps["svgContrast"] {
  return value === "none" ? "none" : value === "auto" ? "auto" : undefined;
}

function mapNumberInputVariant(
  value: string | undefined,
): PLNumberInputVariant | undefined {
  if (value === "default" || value === "minimal" || value === "emphasis") {
    return value;
  }

  return undefined;
}

function flag(value: string | undefined, fallback = false): boolean {
  if (value === undefined) return fallback;
  return ["", "true", "t", "1"].includes(value.trim().toLowerCase());
}

function choiceProps(attrs: RawAttributes): PLMultipleChoiceProps {
  return {
    answersName: attrs["answers-name"],
    inline: flag(attrs.inline),
    randomize: flag(attrs.randomize, true),
    style: attrs.style,
    multiple: flag(attrs.multiple),
  };
}

export const TagAttributeMapping: {
  // eslint-disable-next-line no-unused-vars
  [K in keyof TagRegistry]: (...args: [RawAttributes]) => TagRegistry[K];
} = {
  "pl-question-panel": (attrs) => ({
    className: attrs["classname"] || attrs["class"],
    size: attrs["size"],
    variant: attrs["variant"],
  }),
  "pl-solution-panel": (attrs) => ({
    className: attrs["classname"] || attrs["class"],
    size: attrs["size"],
    variant: attrs["variant"],
    autoShowAll: flag(attrs["show-all"]),
    title: attrs["title"],
    subtitle: attrs["subtitle"],
  }),
  "pl-number-input": (attrs) => ({
    answerName: attrs["answers-name"],
    comparison: attrs["comparison"] ?? "exact",
    digits: Number(attrs["digits"] ?? 3),
    label: attrs["label"] ?? "",
    className: attrs["classname"] || attrs["class"],
    variant: mapNumberInputVariant(attrs["variant"]),
  }),
  "pl-number-input-fixed": (attrs) => ({
    answerName: attrs["answers-name"],
    correctAnswerFixed: attrs["correct-answer-fixed"] ?? "",
    comparison: attrs["comparison"] ?? "exact",
    digits: Number(attrs["digits"] ?? 3),
    label: attrs["label"] ?? "",
    className: attrs["classname"] || attrs["class"],
    variant: mapNumberInputVariant(attrs["variant"]),
  }),
  "pl-symbolic-input": (attrs) => ({
    answerName: attrs["answers-name"],
    comparison: attrs["comparison"] ?? "exact",
    digits: Number(attrs["digits"] ?? 3),
    label: attrs["label"] ?? "",
    className: attrs["classname"] || attrs["class"],
    variant: mapNumberInputVariant(attrs["variant"]),
  }),
  "pl-figure": (attrs) => ({
    src: attrs["src"],
    alt: attrs["alt"],
    filename: attrs["filename"] || attrs["file-name"],
    className: attrs["classname"] || attrs["class"],
    size: attrs["size"],
    variant: attrs["variant"],
    svgContrast: mapSvgContrast(attrs["svg-contrast"] || attrs["svgcontrast"]),
    useClientFilesDir: flag(attrs["legacy"]),
  }),
  "pl-hint": (attrs) => ({
    level: attrs["level"],
    variant: attrs["variant"],
    className: attrs["classname"] || attrs["class"],
  }),
  "pl-derivation-step": (attrs) => ({
    className: attrs["class"] || attrs["classname"],
  }),
  "pl-derivation-container": (attrs) => ({
    title: attrs["title"],
    subtitle: attrs["subtitle"],
    reference: attrs["reference"],
    autoShowAll: flag(attrs["show-all"]),
    className: attrs["class"] || attrs["classname"],
    size: attrs["size"],
    variant: attrs["variant"],
  }),
  "pl-answer": (attrs) => ({
    correct: flag(attrs["correct"]) ? "true" : "false",
    value: attrs["value"],
    answerKey: attrs["answer-key"] || attrs["key"],
    disabled: flag(attrs["disabled"]),
  }),
  "pl-multiple-choice": choiceProps,
  "pl-checkbox": choiceProps,
  "pl-match": (attrs) => ({
    answersName: attrs["answers-name"],
    type: attrs["type"] ?? "match",
    leftTitle: attrs["left-title"] ?? "Prompt",
    rightTitle: attrs["right-title"] ?? "Match",
    className: attrs["classname"] || attrs["class"],
  }),
  "pl-item": (attrs) => ({
    left: attrs["left"] ?? "",
    right: attrs["right"] ?? "",
    seq: attrs["seq"] ?? "",
    dist: flag(attrs["dist"]) ? "t" : "f",
    comment: attrs["comment"] ?? "",
  }),
  "pl-parsons-sequential": (attrs) => ({
    answersName: attrs["answers-name"],
    type: attrs["type"] ?? "sequential",
    className: attrs["classname"] || attrs["class"],
  }),
};
