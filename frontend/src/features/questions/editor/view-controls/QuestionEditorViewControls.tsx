import { RuntimeToggle } from "../../engine";
import { useQuestionAccess } from "../access/context";
import type { useEditorQuestionController } from "../controllers/useEditorQuestionController";
import { RuntimePreviewStatus, RuntimeSettingsAction } from "../runtime";
import { useQuestionEditorContext } from "../store/context";
import type { QuestionEditorPane } from "../store/types";
import { ActivePanesToggle } from "./ActivePanesToggle";
import { LayoutToggle } from "./LayoutToggle";
import { getAvailableQuestionEditorPanes } from "./questionEditorPaneAccess";

type QuestionEditorViewControlsProps = {
  qid: string;
  adaptive: boolean;
  execution: ReturnType<typeof useEditorQuestionController>;
  visiblePanes: QuestionEditorPane[];
};

export function QuestionEditorViewControls({
  qid,
  adaptive,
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
  const refreshSource = useQuestionEditorContext((s) => s.refreshSource);
  const canConfigure = adaptive && capabilities.canEdit;
  const editableRuntime = canConfigure ? activeRuntime : null;

  const availablePanes = getAvailableQuestionEditorPanes(capabilities);

  return (
    <>
      <section className="flex flex-wrap items-center gap-x-6 gap-y-3 border-b border-border bg-surface-strong/80 px-4 py-2.5">
        {availablePanes.length > 1 && (
          <LayoutToggle value={layoutMode} onChange={setLayoutMode} />
        )}
        {(toggle.options.length > 0 || canConfigure) && (
          <div className="flex items-center gap-1.5">
            <RuntimeToggle {...toggle} />
            {canConfigure && (
              <RuntimeSettingsAction
                qid={qid}
                activeLanguage={toggle.value}
                disabled={savingDefault}
                onUpdated={(records, refresh) => {
                  execution.applyRuntimes(records, !refresh);
                  if (refresh) refreshSource();
                }}
              />
            )}
          </div>
        )}
        <ActivePanesToggle
          activePanes={visiblePanes}
          availablePanes={availablePanes}
          onTogglePane={layoutMode === "single" ? showSinglePane : togglePane}
        />
      </section>
      {editableRuntime && !isUsingDefault && (
        <RuntimePreviewStatus
          runtime={editableRuntime}
          saving={savingDefault}
          onMakeDefault={() => {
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
