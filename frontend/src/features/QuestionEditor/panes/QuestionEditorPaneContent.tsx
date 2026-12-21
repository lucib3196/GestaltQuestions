import type { QuestionRuntimeLanguage } from "../../../services/QuestionRuntime";
import QuestionFileEditor from "../files/QuestionFileEditor";
import { QuestionPreviewPane } from "../preview/QuestionPreviewPane";
import type { QuestionEditorPane } from "../store/types";

type QuestionEditorPaneContentProps = {
  pane: QuestionEditorPane;
  qid: string;
  serverMode: QuestionRuntimeLanguage | null;
};

export function QuestionEditorPaneContent({
  pane,
  qid,
  serverMode,
}: QuestionEditorPaneContentProps) {
  switch (pane) {
    case "livePreview":
      return <QuestionPreviewPane qid={qid} serverMode={serverMode} />;
    case "editor":
      return <QuestionFileEditor qid={qid} />;
  }
}
