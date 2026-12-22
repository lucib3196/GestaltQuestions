import type { ToolMessage } from "langchain";
import { toast } from "react-toastify";

import { type QuestionCreate, QuestionsApi } from "../../questions/api";
import type { ToolExecute, UnknownRecord } from "../instance/types";
import { extractToolPayload } from "../utils/parsingUtils";

export type QuestionPreviewPayload = {
  files: File[];
  metadata: QuestionCreate;
};

export function parseQuestionPayload(msg: ToolMessage): QuestionPreviewPayload {
  type PayloadFile = {
    filename: string;
    extension?: string;
    content: string;
  };

  const payload = extractToolPayload(msg);
  if (!payload || typeof payload !== "object") {
    throw new Error("Invalid tool payload for final_question_payload");
  }

  const obj = payload as UnknownRecord;

  const qMeta =
    "metadata" in obj && obj.metadata && typeof obj.metadata === "object"
      ? (obj.metadata as QuestionCreate)
      : null;

  if (!qMeta) {
    throw new Error("Cannot parse metadata for the question");
  }

  const rawFiles = "files" in obj ? obj.files : null;

  const filePayload: File[] = Array.isArray(rawFiles)
    ? rawFiles
        .filter(
          (f): f is PayloadFile =>
            !!f &&
            typeof f === "object" &&
            "filename" in f &&
            typeof (f as PayloadFile).filename === "string" &&
            "content" in f &&
            typeof (f as PayloadFile).content === "string",
        )
        .map((f) => new File([f.content], f.filename, { type: "text/plain" }))
    : rawFiles && typeof rawFiles === "object"
      ? Object.entries(rawFiles as Record<string, unknown>).map(
          ([filename, content]) =>
            new File(
              [typeof content === "string" ? content : JSON.stringify(content)],
              filename,
              {
                type: "text/plain",
              },
            ),
        )
      : [];
  return { files: filePayload, metadata: qMeta };
}

function applySubmissionMetadata(metadata: QuestionCreate): QuestionCreate {
  return {
    ...metadata,
    ai_generated: true,
  };
}
export const submitFinalQuestionPayload: ToolExecute<
  QuestionPreviewPayload
> = async ({ payload, ctx }) => {
  const token = ctx?.token;
  if (!token) throw new Error("Missing auth token");
  const metadata = applySubmissionMetadata(payload.metadata);

  try {
    const qCreated = await QuestionsApi.createQuestion(token, metadata);
    const qId = qCreated.id;
    if (payload.files) {
      await QuestionsApi.uploadFiles(token, qId, payload.files);
    }
    toast.success("Created question success");
  } catch (error) {
    console.log(error);
    toast.error("Created question failed");
  }
};
