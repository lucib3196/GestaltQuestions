import type { ReviewConfig } from "langchain";

import {
  approvalActionButtonStyles,
  approvalActionFooterClassName,
} from "./approvalStyles";

type AllowedDecisions = NonNullable<ReviewConfig["allowedDecisions"]>;

export function ApprovalActions({
  allowed,
  isProcessing,
  setIsEditing,
  setIsRejected,
  onApprove,
}: {
  allowed: AllowedDecisions;
  isProcessing: boolean;
  onApprove: () => void;
  setIsRejected: () => void;
  setIsEditing: () => void;
}) {
  const canApprove = allowed.includes("approve");
  const canEdit = allowed.includes("edit");
  const canReject = allowed.includes("reject");

  return (
    <div className={approvalActionFooterClassName}>
      {canApprove && (
        <button
          type="button"
          disabled={isProcessing}
          className={approvalActionButtonStyles.approve}
          onClick={onApprove}
        >
          Approve
        </button>
      )}
      {canEdit && (
        <button
          type="button"
          disabled={isProcessing}
          className={approvalActionButtonStyles.edit}
          onClick={setIsEditing}
        >
          Edit
        </button>
      )}
      {canReject && (
        <button
          type="button"
          disabled={isProcessing}
          className={approvalActionButtonStyles.reject}
          onClick={setIsRejected}
        >
          Reject
        </button>
      )}
    </div>
  );
}
