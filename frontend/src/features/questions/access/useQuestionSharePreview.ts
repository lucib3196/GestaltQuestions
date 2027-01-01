import { isAxiosError } from "axios";
import { useEffect, useRef, useState } from "react";

import type { ShareableAccessLevel } from "../../access/types";
import { useAuth } from "../../auth";
import QuestionAccessApi from "../api/questionAccessApi";
import type {
  QuestionCollaboratorRead,
  QuestionSharePreviewRead,
} from "../api/questionAccessTypes";
import { getQuestionShareOutcome } from "./questionShareOutcome";

type PendingQuestionChange = {
  person: QuestionCollaboratorRead;
  proposed: ShareableAccessLevel | null;
};

export type ActiveReview = { change: PendingQuestionChange } & (
  | { status: "loading" }
  | {
      status: "ready";
      preview: QuestionSharePreviewRead;
      outcome: NonNullable<ReturnType<typeof getQuestionShareOutcome>>;
    }
  | { status: "error"; message: string }
);

type PreviewState = ActiveReview | { status: "idle" | "denied" | "stale" };

export function useQuestionSharePreview(
  questionId: string,
  refresh: () => void,
) {
  const { user } = useAuth();
  const [state, setState] = useState<PreviewState>({ status: "idle" });
  const controller = useRef<AbortController | null>(null);

  useEffect(() => () => controller.current?.abort(), [questionId, user]);

  function cancel() {
    controller.current?.abort();
    controller.current = null;
    setState({ status: "idle" });
  }

  function stale() {
    controller.current?.abort();
    setState({ status: "stale" });
    refresh();
  }

  async function begin(
    person: QuestionCollaboratorRead,
    proposed: ShareableAccessLevel | null,
  ) {
    if (
      !user ||
      !person.direct ||
      person.direct === "owner" ||
      person.direct === proposed
    )
      return;
    controller.current?.abort();
    const request = new AbortController();
    controller.current = request;
    const change = { person, proposed };
    setState({ status: "loading", change });

    try {
      const token = await user.getIdToken();
      if (request.signal.aborted) return;
      const preview = await QuestionAccessApi.previewChange(
        token,
        questionId,
        {
          target_user_id: person.user_id,
          proposed_direct: proposed,
        },
        request.signal,
      );
      if (request.signal.aborted) return;
      if (!preview) throw new Error("Missing preview");
      if (
        preview.direct !== person.direct ||
        preview.proposed_direct !== proposed ||
        preview.before !== person.effective ||
        preview.before_source !== person.source
      ) {
        stale();
        return;
      }
      const outcome = getQuestionShareOutcome(
        person.name.trim() || "Unnamed collaborator",
        preview,
      );
      if (!outcome) throw new Error("Incomplete preview");
      setState({ status: "ready", change, preview, outcome });
    } catch (error) {
      if (request.signal.aborted) return;
      const status = isAxiosError(error) ? error.response?.status : undefined;
      if (status === 401 || status === 403) setState({ status: "denied" });
      else if (status === 404) stale();
      else
        setState({
          status: "error",
          change,
          message:
            status === 422
              ? "Could not check this permission. Review the selected role."
              : "Could not check what will change.",
        });
    }
  }

  function retry() {
    if (state.status === "error")
      void begin(state.change.person, state.change.proposed);
  }

  return { state, begin, cancel, retry, stale };
}
