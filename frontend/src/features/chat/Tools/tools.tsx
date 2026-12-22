import type { ToolDefinition, ToolName } from "../instance/types";
import {
  parseQuestionPayload,
  submitFinalQuestionPayload,
} from "./finalQuestionPayloadTools";

import { QuestionReviewCard } from "./QuestionReviewCard";

export const tools: Partial<Record<ToolName, ToolDefinition<any>>> = {
  final_question_payload: {
    parse: parseQuestionPayload,
    Preview: QuestionReviewCard,
    execute: submitFinalQuestionPayload,
  },
};
