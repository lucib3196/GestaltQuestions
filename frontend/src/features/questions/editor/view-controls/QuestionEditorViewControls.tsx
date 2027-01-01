import { SlidersHorizontal } from "lucide-react";
import { useState } from "react";

import { RuntimeToggle } from "../../engine";
import { useQuestionAccess } from "../access/context";
import type { useEditorQuestionController } from "../controllers/useEditorQuestionController";
import { RuntimePreviewStatus } from "../runtime/RuntimePreviewStatus";
import { useQuestionEditorContext } from "../store/context";
import type { QuestionEditorPane } from "../store/types";
import { ActivePanesToggle } from "./ActivePanesToggle";
import { LayoutToggle } from "./LayoutToggle";
import { getAvailableQuestionEditorPanes } from "./questionEditorPaneAccess";

type QuestionEditorViewControlsProps = {
  execution: ReturnType<typeof useEditorQuestionController>;
  visiblePanes: QuestionEditorPane[];
};

export function QuestionEditorViewControls({
  execution,
  visiblePanes,
}: QuestionEditorViewControlsProps) {
  const layoutMode = useQuestionEditorContext((s) => s.layoutMode);
  const setLayoutMode = useQuestionEditorContext((s) => s.setLayoutMode);
  const togglePane = useQuestionEditorContext((s) => s.togglePane);
  const showSinglePane = useQuestionEditorContext((s) => s.showSinglePane);
  const { capabilities } = useQuestionAccess();

  const {
    toggle,
    activeRuntime,
    isUsingDefault,
    savingDefault,
    defaultError,
    makeDefault,
  } = execution;
  const [showDetails, setShowDetails] = useState<boolean | null>(null);
  const editableRuntime = capabilities.canEdit ? activeRuntime : null;
  const expanded = showDetails ?? !isUsingDefault;

  const availablePanes = getAvailableQuestionEditorPanes(capabilities);

  return (
    <>
      <section className="flex flex-wrap items-center gap-x-6 gap-y-3 border-b border-border bg-surface-strong/80 px-4 py-2.5">
        {availablePanes.length > 1 && (
          <LayoutToggle value={layoutMode} onChange={setLayoutMode} />
        )}
        {toggle.options.length > 0 && (
          <div className="flex items-center gap-1.5">
            <RuntimeToggle
              {...toggle}
              onChange={(next) => {
                setShowDetails(null);
                toggle.onChange(next);
              }}
            />
            {editableRuntime && (
              <button
                type="button"
                aria-label="Runtime details"
                title="Runtime details"
                aria-expanded={expanded}
                onClick={() => setShowDetails(!expanded)}
                className="rounded-md p-2 text-text-muted hover:bg-surface-muted hover:text-text"
              >
                <SlidersHorizontal aria-hidden="true" className="size-4" />
              </button>
            )}
          </div>
        )}
        <ActivePanesToggle
          activePanes={visiblePanes}
          availablePanes={availablePanes}
          onTogglePane={layoutMode === "single" ? showSinglePane : togglePane}
        />
      </section>
      {editableRuntime && expanded && (
        <RuntimePreviewStatus
          runtime={editableRuntime}
          saving={savingDefault}
          onMakeDefault={() => {
            setShowDetails(null);
            void makeDefault();
          }}
        />
      )}
      {editableRuntime && !isUsingDefault && defaultError && (
        <p className="px-4 py-2 text-sm" role="alert">
          Could not save default. {defaultError}
        </p>
      )}
    </>
  );
}
