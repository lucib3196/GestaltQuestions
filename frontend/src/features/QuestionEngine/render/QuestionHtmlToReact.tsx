import { MathJax } from "better-react-mathjax";
import DOMPurify from "dompurify";
import parse, { type DOMNode, domToReact } from "html-react-parser";
import { createElement, memo, type ReactElement, type ReactNode } from "react";

import {
  ComponentMap,
  TagAttributeMapping,
  type ValidComponents,
} from "./registry";
import RenderErrorBoundary from "./RenderErrorBoundary";

function isQuestionTag(name: string): name is ValidComponents {
  return Object.hasOwn(ComponentMap, name);
}

function renderTag<K extends ValidComponents>(
  name: K,
  attributes: Record<string, string>,
  children: ReactNode,
  answerNames: Set<string>,
) {
  const props = TagAttributeMapping[name](attributes);
  if ("answerName" in props || "answersName" in props) {
    const key = "answerName" in props ? props.answerName : props.answersName;
    if (!key?.trim()) throw new Error("<" + name + "> requires answers-name.");
    if (
      "correctAnswerFixed" in props &&
      !String(props.correctAnswerFixed).trim()
    )
      throw new Error("<" + name + "> requires correct-answer-fixed.");
    if (answerNames.has(key)) throw new Error("Duplicate answers-name: " + key);
    answerNames.add(key);
  }
  return createElement(ComponentMap[name], props, children);
}

function ParsedQuestion({ html }: { html: string }) {
  const answerNames = new Set<string>();
  function replace(node: DOMNode): ReactElement | undefined {
    if (node.type !== "tag" || !isQuestionTag(node.name)) return;
    const children = domToReact(node.children as DOMNode[], { replace });
    return renderTag(node.name, node.attribs, children, answerNames);
  }

  // HTML parsers otherwise nest following siblings inside self-closing custom elements.
  const expanded = html.replace(
    /<(pl-[\w-]+)\b((?:[^"'<>]|"[^"]*"|'[^']*')*)\/>/gi,
    "<$1$2></$1>",
  );
  const clean = DOMPurify.sanitize(expanded, {
    ADD_TAGS: Object.keys(ComponentMap),
    ADD_ATTR: [
      "answers-name",
      "correct-answer-fixed",
      "digits",
      "comparison",
      "variant",
      "classname",
      "filename",
      "file-name",
      "svg-contrast",
      "svgcontrast",
      "legacy",
      "show-all",
      "subtitle",
      "reference",
      "level",
      "correct",
      "answer-key",
      "key",
      "inline",
      "randomize",
      "left-title",
      "right-title",
      "left",
      "right",
      "seq",
      "dist",
      "comment",
    ],
    // Textual metadata can contain colons. URL-bearing attributes keep normal filtering.
    ADD_URI_SAFE_ATTR: [
      "left",
      "right",
      "label",
      "comment",
      "left-title",
      "right-title",
      "subtitle",
      "answers-name",
      "answer-key",
    ],
    FORBID_TAGS: ["style", "form"],
  });
  return (
    <MathJax>
      <div className="flex flex-col gap-5">{parse(clean, { replace })}</div>
    </MathJax>
  );
}

const QuestionHTMLToReact = memo(function QuestionHTMLToReact({
  html,
}: {
  html: string | null;
}) {
  if (!html) return null;
  return (
    <RenderErrorBoundary key={html}>
      <ParsedQuestion html={html} />
    </RenderErrorBoundary>
  );
});
export default QuestionHTMLToReact;
