import { useParams } from "react-router-dom";

import { QuestionView, RuntimeToggle } from "../engine";
import { QuestionInstanceProvider } from "../engine/instance";
import { usePublicQuestionController } from "./controllers/usePublicQuestionController";
/** Start a fresh rendering session when the route question changes. */
export default function PublishedQuestionPage() {
  const { qid } = useParams<{ qid: string }>();
  if (!qid) return <div className="text-text-muted">Missing question id.</div>;
  return (
    <QuestionInstanceProvider key={qid}>
      <PublishedQuestionBody qid={qid} />
    </QuestionInstanceProvider>
  );
}

/** Use the backend default until the user explicitly selects a language. */
function PublishedQuestionBody({ qid }: { qid: string }) {
  const {
    toggle,
    loadingRuntimes: loading,
    runtimeListError: error,
  } = usePublicQuestionController(qid);

  return (
    <div className="flex w-full flex-col gap-3">
      <RuntimeToggle {...toggle} />
      {loading && (
        <div className="rounded-md border border-border bg-surface px-4 py-2 text-sm text-text-muted">
          Loading runtimes...
        </div>
      )}

      {error && (
        <div className="rounded-md border border-red-300 bg-red-50 px-4 py-2 text-sm text-red-700">
          {error}
        </div>
      )}

      <QuestionView />
    </div>
  );
}
