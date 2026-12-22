import { useAuth } from "../../services/Auth";
import { QuestionInstanceProvider } from "../QuestionEngine/instance";
import { QuestionAccessGate } from "./access/QuestionAccessGate";
import type { QuestionEditorAccessSchema } from "./access/types";
import { QuestionEditorShell } from "./layout/QuestionEditorShell";
import { QuestionEditorProvider } from "./store/QuestionEditorProvider";

/** Own editor providers for the lifetime of one question. */
export function QuestionEditorSession({ qid }: { qid: string }) {
  const { user } = useAuth();
  return (
    <QuestionEditorProvider<QuestionEditorAccessSchema> key={user?.uid}>
      <QuestionAccessGate qid={qid}>
        <QuestionInstanceProvider>
          <QuestionEditorShell qid={qid} />
        </QuestionInstanceProvider>
      </QuestionAccessGate>
    </QuestionEditorProvider>
  );
}
