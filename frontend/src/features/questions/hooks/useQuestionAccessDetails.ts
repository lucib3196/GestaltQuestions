import { useAccessRequest } from "../../access/hooks";
import QuestionAccessApi from "../api/questionAccessApi";

/** Load the question owner's visible collaborator roster. */
export function useQuestionAccessBreakdown(questionId: string) {
  return useAccessRequest(questionId, QuestionAccessApi.getBreakdown);
}

/** Load the current developer's permission explanation. */
export function useMyQuestionAccess(questionId: string) {
  return useAccessRequest(questionId, QuestionAccessApi.getMyAccess);
}
