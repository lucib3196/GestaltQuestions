import { accessLabels } from "../../access/components/accessLevels";
import type { QuestionSharePreviewRead } from "../api";

type ShareOutcome = { summary: string | null };

/** Only present complete server outcomes for confirmation. */
export function getQuestionShareOutcome(
  name: string,
  preview: QuestionSharePreviewRead,
): ShareOutcome | null {
  const { before, after, outcome, after_source, source_restricted, remaining } =
    preview;
  if (
    after === null &&
    after_source === null &&
    preview.proposed_direct === null
  ) {
    if (outcome === "none" && !preview.published) return { summary: null }; // The removal dialog names the question in its description.
    if (outcome === "public_only" && preview.published)
      return {
        summary: `${name} can still view the published question, like anyone else.`,
      };
    return null;
  }

  if (
    !after ||
    after === "owner" ||
    !accessLabels[after] ||
    !["unchanged", "reduced", "increased"].includes(outcome) ||
    (outcome === "unchanged") !== (before === after)
  )
    return null;

  if (after_source === "direct") {
    if (after !== preview.proposed_direct) return null;
    if (outcome === "unchanged")
      return { summary: "What they can do will stay the same." };
    if (after === "full")
      return { summary: "They’ll also be able to delete this question." };
    if (after === "edit")
      return {
        summary:
          before === "full"
            ? "They’ll no longer be able to delete this question."
            : "They’ll be able to edit and publish this question.",
      };
    return { summary: "They’ll no longer be able to edit this question." };
  }
  if (
    after_source !== "collection" ||
    after === "full" ||
    typeof source_restricted !== "boolean" ||
    !Array.isArray(remaining)
  )
    return null;

  const source = source_restricted
    ? "a private collection"
    : remaining.find((path) => path.level === after)?.title || "a collection";
  const ability = after === "edit" ? "edit" : "view";
  return { summary: `${name} can still ${ability} through ${source}.` };
}
