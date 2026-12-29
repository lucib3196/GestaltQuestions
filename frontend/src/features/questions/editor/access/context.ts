import { createContext, useContext } from "react";

import type { AccessLevel } from "../../../access";
import { buildQuestionCapabilities } from "./capabilities";

export const QuestionAccessContext = createContext<AccessLevel | null>(null);

export function useQuestionAccess() {
  const level = useContext(QuestionAccessContext);
  if (!level) throw new Error("Missing QuestionAccessGate");
  return { level, capabilities: buildQuestionCapabilities(level) };
}
