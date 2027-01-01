import { accessLabels } from "../../access/components/accessLevels";
import type { QuestionSharePreviewRead } from "../api";

type ShareOutcome = { summary: string; explanation?: string };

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
    if (outcome === "none" && !preview.published)
      return { summary: `${name} will lose access to this question.` };
    if (outcome === "public_only" && preview.published)
      return {
        summary: `${name} will still be able to view the published question, like anyone else.`,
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

  const summary =
    outcome === "unchanged"
      ? `${name} will keep ${after === "full" ? "Full access" : accessLabels[after] + " access"}.`
      : `${name}'s role will change from ${accessLabels[before]} to ${accessLabels[after]}.`;

  if (after_source === "direct")
    return after === preview.proposed_direct ? { summary } : null;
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
  return {
    summary,
    explanation: `They can ${ability} this question through ${source}.`,
  };
}
