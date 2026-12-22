import { type ComponentProps, useMemo } from "react";

import { RuntimeToggle } from "../../QuestionEngine";
import { useQuestionEditorContext } from "../store/context";
import type { QuestionEditorPane } from "../store/types";
import { ActivePanesToggle } from "./ActivePanesToggle";
import { LayoutToggle } from "./LayoutToggle";
import { getAvailableQuestionEditorPanes } from "./questionEditorPaneAccess";

type QuestionEditorViewControlsProps = {
  runtimeToggle: ComponentProps<typeof RuntimeToggle>;
  visiblePanes: QuestionEditorPane[];
};

export function QuestionEditorViewControls({
  runtimeToggle,
  visiblePanes,
}: QuestionEditorViewControlsProps) {
  const layoutMode = useQuestionEditorContext((s) => s.layoutMode);
  const setLayoutMode = useQuestionEditorContext((s) => s.setLayoutMode);
  const togglePane = useQuestionEditorContext((s) => s.togglePane);
  const showSinglePane = useQuestionEditorContext((s) => s.showSinglePane);
  const capabilities = useQuestionEditorContext((s) => s.capabilities);

  const availablePanes = useMemo(
    () => getAvailableQuestionEditorPanes(capabilities),
    [capabilities],
  );

  return (
    <section className="flex flex-wrap items-center gap-x-6 gap-y-3 border-b border-border bg-surface-strong/80 px-4 py-2.5">
      {availablePanes.length > 1 && (
        <LayoutToggle value={layoutMode} onChange={setLayoutMode} />
      )}
      <RuntimeToggle {...runtimeToggle} />
      <ActivePanesToggle
        activePanes={visiblePanes}
        availablePanes={availablePanes}
        onTogglePane={layoutMode === "single" ? showSinglePane : togglePane}
      />
    </section>
  );
}
