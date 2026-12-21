import { useState } from "react";
import { useParams } from "react-router-dom";

import type { QuestionRuntimeLanguage } from "../../services";
import {
  QuestionRender,
  RuntimeToggle,
  useGetQuestionRunTimes,
} from "../QuestionEngine";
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
  return <GeneralQuestionRenderBody key={qid} qid={qid} />;
}

/** Use the backend default until the user explicitly selects a language. */
function GeneralQuestionRenderBody({ qid }: { qid: string }) {
  const { runtimeLanguages, defaultRuntimeLanguage, loading, error } =
    useGetQuestionRunTimes(qid);
  const [serverMode, setServerMode] = useState<QuestionRuntimeLanguage | null>(
    null,
  );
  const selectedLanguage =
    serverMode && runtimeLanguages.includes(serverMode) ? serverMode : null;

  return (
    <div className="flex w-full flex-col gap-3">
      <RuntimeToggle
        value={selectedLanguage ?? defaultRuntimeLanguage}
        options={runtimeLanguages}
        onChange={setServerMode}
      />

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

      <QuestionRender qid={qid} serverSettings={selectedLanguage} />
    </div>
  );
}
