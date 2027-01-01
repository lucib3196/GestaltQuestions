import { isAxiosError } from "axios";

import { useAccessRequest } from "../../access/hooks";
import ResourceAccessApi from "../../access/resourceAccessApi";
import { useQuestionAccessBreakdown } from "../hooks/useQuestionAccessDetails";
import { questionGrantsMatch } from "./questionAccess";

function isPermissionError(error: unknown) {
  return (
    isAxiosError(error) &&
    (error.response?.status === 401 || error.response?.status === 403)
  );
}

export function useQuestionSharing(questionId: string) {
  const breakdown = useQuestionAccessBreakdown(questionId);
  const grants = useAccessRequest(
    questionId,
    ResourceAccessApi.listAccessDetails,
  );

  const denied =
    isPermissionError(breakdown.error) || isPermissionError(grants.error);
  const loading = breakdown.loading || grants.loading;
  const inconsistent = Boolean(
    breakdown.access &&
    grants.access &&
    !questionGrantsMatch(breakdown.access, grants.access),
  );

  function refresh() {
    breakdown.refresh();
    grants.refresh();
  }

  return {
    breakdown: denied ? null : breakdown.access,
    grants: denied ? null : grants.access,
    breakdownError: breakdown.error,
    grantsError: grants.error,
    loading,
    denied,
    inconsistent,
    refresh,
    canModify: Boolean(
      !denied && !loading && !inconsistent && breakdown.access && grants.access,
    ),
  };
}
