import { useAuth } from "../../auth";
import { QuestionInstanceProvider } from "../engine/instance";
import { QuestionAccessGate } from "./access/QuestionAccessGate";
import { QuestionEditorShell } from "./layout/QuestionEditorShell";
import { QuestionEditorProvider } from "./store/QuestionEditorProvider";

/** Own editor providers for the lifetime of one question. */
export function QuestionEditorSession({ qid }: { qid: string }) {
  const { user } = useAuth();
  return (
    <QuestionEditorProvider key={user?.uid}>
      <QuestionAccessGate qid={qid}>
        <QuestionInstanceProvider>
          <QuestionEditorShell qid={qid} />
        </QuestionInstanceProvider>
      </QuestionAccessGate>
    </QuestionEditorProvider>
  );
}
