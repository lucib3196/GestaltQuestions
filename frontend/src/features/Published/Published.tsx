import { useParams } from "react-router-dom";

import { QuestionView, RuntimeToggle } from "../QuestionEngine";
import { QuestionInstanceProvider } from "../QuestionEngine/instance";
import { usePublicQuestionController } from "./controllers/usePublicQuestionController";
import { PublishedShell } from "./layout/PublishedShell";
import { QuestionsView } from "./views/QuestionsView";

export default function Published() {
  return (
    <PublishedShell>
      <QuestionsView />
    </PublishedShell>
  );
}

/** Start a fresh rendering session when the route question changes. */
export function GeneralQuestionRender() {
  const { qid } = useParams<{ qid: string }>();
  if (!qid) return <div className="text-text-muted">Missing question id.</div>;
  return (
    <QuestionInstanceProvider key={qid}>
      <GeneralQuestionRenderBody qid={qid} />
    </QuestionInstanceProvider>
  );
}

/** Use the backend default until the user explicitly selects a language. */
function GeneralQuestionRenderBody({ qid }: { qid: string }) {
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
