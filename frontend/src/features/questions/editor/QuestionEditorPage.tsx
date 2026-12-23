import { useParams } from "react-router-dom";

import { QuestionBookmarksProvider } from "../bookmarks/QuestionBookmarks";
import { QuestionEditorSession } from "./QuestionEditorSession";

/** Resolve the route and reset its editor session when the question changes. */
export default function QuestionEditorPage() {
  const { qid } = useParams<{ qid: string }>();
  if (!qid) return <div className="text-text-muted">Missing question id.</div>;

  return (
    <QuestionBookmarksProvider>
      <QuestionEditorSession key={qid} qid={qid} />
    </QuestionBookmarksProvider>
  );
}
