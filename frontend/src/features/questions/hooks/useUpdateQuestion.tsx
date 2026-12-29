import { useCallback, useState } from "react";
import { toast } from "react-toastify";

import { useAuth } from "../../auth";
import QuestionsApi from "../api/questionsApi";
import type { QuestionUpdate } from "../api/types";

export function useUpdateQuestion() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { user } = useAuth();

  const updateQuestion = useCallback(
    async (questionId: string, payload: QuestionUpdate) => {
      setLoading(true);
      setError(null);

      if (!user) {
        const message = "You must be signed in to update questions.";
        setError(message);
        toast.error(message);
        setLoading(false);
        return;
      }

      try {
        const token = await user.getIdToken();
        const updated = await QuestionsApi.updateQuestion(
          token,
          questionId,
          payload,
        );

        toast.success("Question updated successfully.");
        return updated;
      } catch (err) {
        const message =
          err instanceof Error ? err.message : "Failed to update question";

        setError(message);
        toast.error(message);
      } finally {
        setLoading(false);
      }
    },
    [user],
  );

  return { updateQuestion, loading, error };
}
