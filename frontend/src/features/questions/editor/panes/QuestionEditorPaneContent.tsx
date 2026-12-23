import QuestionFileEditor from "../files/QuestionFileEditor";
import { QuestionPreviewPane } from "../preview/QuestionPreviewPane";
import type { QuestionEditorPane } from "../store/types";

type QuestionEditorPaneContentProps = {
  pane: QuestionEditorPane;
  qid: string;
};

export function QuestionEditorPaneContent({
  pane,
  qid,
}: QuestionEditorPaneContentProps) {
  switch (pane) {
    case "livePreview":
      return <QuestionPreviewPane />;
    case "editor":
      return <QuestionFileEditor qid={qid} />;
  }
}
