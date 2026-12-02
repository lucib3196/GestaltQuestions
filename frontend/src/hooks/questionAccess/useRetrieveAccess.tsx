import {
  type CurrentQuestionAccess,
  QuestionAccessApi,
} from "../../services/Access";
import { useRetrieveAccess as useResourceRetrieveAccess } from "../resourceAccess";

export function useRetrieveAccess(questionId: string) {
  return useResourceRetrieveAccess<CurrentQuestionAccess>(questionId, {
    resourceName: "question",
    retrieveRequest: QuestionAccessApi.retrieveAccess,
  });
}
