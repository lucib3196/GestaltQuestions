import { useQuestionAccess } from "../access/context";
import { useQuestionEditorContext } from "../store/context";
import type { QuestionEditorPane } from "../store/types";
import {
  filterAvailableQuestionEditorPanes,
  getAvailableQuestionEditorPanes,
} from "../view-controls/questionEditorPaneAccess";

export function useQuestionEditorPaneSelection(): QuestionEditorPane[] {
  const layoutMode = useQuestionEditorContext((s) => s.layoutMode);
  const activePanes = useQuestionEditorContext((s) => s.activePanes);
  const splitPaneOrder = useQuestionEditorContext((s) => s.splitPaneOrder);
  const { capabilities } = useQuestionAccess();

  const availablePanes = getAvailableQuestionEditorPanes(capabilities);

  const allowedActivePanes = filterAvailableQuestionEditorPanes(
    activePanes,
    availablePanes,
  );

  if (layoutMode === "split") {
    const orderedActivePanes = filterAvailableQuestionEditorPanes(
      Array.isArray(splitPaneOrder) ? splitPaneOrder : [],
      allowedActivePanes,
    );
    return allowedActivePanes.length
      ? [...new Set([...orderedActivePanes, ...allowedActivePanes])]
      : availablePanes.slice(0, 1);
  }

  return allowedActivePanes.length
    ? [allowedActivePanes[0]]
    : availablePanes.slice(0, 1);
}
