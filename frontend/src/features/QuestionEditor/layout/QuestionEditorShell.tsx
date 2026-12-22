import { useState } from "react";

import { useQuestionMetadata } from "../../../hooks/developerQuestions";
import type { QuestionRead } from "../../../services/Questions";
import { QuestionEditorCollections } from "../collections/QuestionEditorCollections";
import { useEditorQuestionController } from "../controllers/useEditorQuestionController";
import { useQuestionEditorPaneSelection } from "../panes/useQuestionEditorPaneSelection";
import { useQuestionEditorContext } from "../store/context";
import { QuestionEditorViewControls } from "../view-controls/QuestionEditorViewControls";
import { QuestionEditorHeader } from "./QuestionEditorHeader";
import { QuestionEditorPaneGroup } from "./QuestionEditorPaneGroup";

type QuestionEditorShellProps = {
  qid: string;
};

export function QuestionEditorShell({ qid }: QuestionEditorShellProps) {
  const [savedMetadata, setSavedMetadata] = useState<QuestionRead | null>(null);
  const { questionMetadata, loading: metadataLoading } =
    useQuestionMetadata(qid);
  const metadata = savedMetadata ?? questionMetadata;
  const { toggle, runtimeListError } = useEditorQuestionController(
    qid,
    metadata?.isAdaptive !== false,
  );
  const refreshSource = useQuestionEditorContext((s) => s.refreshSource);
  const layoutMode = useQuestionEditorContext((s) => s.layoutMode);
  const panesToRender = useQuestionEditorPaneSelection();

  return (
    <div className="flex min-h-0 flex-col overflow-hidden rounded-lg border border-border bg-bg text-text shadow-soft">
      <QuestionEditorHeader
        qid={qid}
        metadata={metadata}
        metadataLoading={metadataLoading}
        onMetadataSaved={(updated) => {
          setSavedMetadata(updated);
          refreshSource();
        }}
      />
      <QuestionEditorCollections qid={qid} />
      <QuestionEditorViewControls
        runtimeToggle={toggle}
        visiblePanes={panesToRender}
      />
      {runtimeListError && (
        <p role="alert">Could not load runtimes. {runtimeListError}</p>
      )}
      <QuestionEditorPaneGroup
        layoutMode={layoutMode}
        panes={panesToRender}
        qid={qid}
      />
    </div>
  );
}
