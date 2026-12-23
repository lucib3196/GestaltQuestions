import type { ReactNode } from "react";

import { useResourceAccess } from "../../../access/hooks";
import { QuestionAccessContext } from "./context";

type QuestionAccessGateProps = {
  qid: string;
  children: ReactNode;
};

export function QuestionAccessGate({ qid, children }: QuestionAccessGateProps) {
  const { access, loading, error } = useResourceAccess(qid, "question");

  if (loading) {
    return (
      <div className="rounded-lg border border-border bg-surface p-4 text-sm text-text-muted">
        Loading question access...
      </div>
    );
  }

  if (error || !access) {
    return (
      <div className="rounded-lg border border-border bg-surface p-4 text-sm text-text-muted">
        You do not have access to this question.
      </div>
    );
  }

  return (
    <QuestionAccessContext.Provider value={access.access_level}>
      {children}
    </QuestionAccessContext.Provider>
  );
}
