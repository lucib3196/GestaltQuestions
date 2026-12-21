import { QuestionInstanceProvider } from "../QuestionEngine/instance/context";
import { QuestionAccessGate } from "./access/QuestionAccessGate";
import type { QuestionEditorAccessSchema } from "./access/types";
import { QuestionEditorShell } from "./layout/QuestionEditorShell";
import { QuestionEditorProvider } from "./store/context";

/** Own editor providers for the lifetime of one question. */
export function QuestionEditorSession({ qid }: { qid: string }) {
  return (
    <QuestionEditorProvider<QuestionEditorAccessSchema>>
      <QuestionAccessGate qid={qid}>
        <QuestionInstanceProvider>
          <QuestionEditorShell qid={qid} />
        </QuestionInstanceProvider>
      </QuestionAccessGate>
    </QuestionEditorProvider>
  );
}
