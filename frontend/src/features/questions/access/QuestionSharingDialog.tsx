import { Dialog, DialogBackdrop, DialogPanel } from "@headlessui/react";
import { useEffect, useRef, useState } from "react";

import { AccessHeader } from "../../access/components";
import { useShareResources } from "../../access/hooks";
import ResourceSharing from "../../access/sharing/ResourceSharing";
import { useAuth } from "../../auth";
import { UserLookupProvider } from "../../users/instance/UserLookupProvider";
import { QuestionAccessList } from "./QuestionAccessList";
import { QuestionRemovalDialog } from "./QuestionRemovalDialog";
import { QuestionRoleReview } from "./QuestionRoleReview";
import { useQuestionSharePreview } from "./useQuestionSharePreview";
import { useQuestionSharing } from "./useQuestionSharing";

type QuestionSharingDialogProps = {
  resourceId: string;
  title: string;
  onClose: () => void;
  onAccessChanged?: (removedLastGrant: boolean) => void;
};

export function QuestionSharingDialog({
  resourceId,
  title,
  onClose,
  onAccessChanged,
}: QuestionSharingDialogProps) {
  const { userData } = useAuth();
  const sharing = useQuestionSharing(resourceId);
  const { breakdown, grants, loading, refresh } = sharing;
  const review = useQuestionSharePreview(resourceId, refresh);
  const { state } = review;
  const active = "change" in state ? state : null;
  const panel = useRef<HTMLDivElement>(null);
  const focusTarget = useRef<string | null>(null);
  const submitting = useRef(false);
  const [removed, setRemoved] = useState(false);

  const { save, saving, failure, success } = useShareResources((change) => {
    setRemoved(change.kind === "remove");
    review.cancel();
    refresh();
    onAccessChanged?.(
      change.kind === "remove" && breakdown?.direct_count === 1,
    );
  });

  const denied =
    sharing.denied ||
    state.status === "denied" ||
    failure?.reason === "permission" ||
    Boolean(breakdown && breakdown.owner_user_id !== userData?.id);
  const canModify = sharing.canModify && !denied && !saving && !!userData;
  const readFailed = Boolean(
    sharing.breakdownError || sharing.grantsError || sharing.inconsistent,
  );
  const disabled = !canModify || !!active;

  useEffect(() => {
    if (active || loading || !focusTarget.current) return;
    const target = focusTarget.current;
    focusTarget.current = null;
    const picker = panel.current?.querySelector<HTMLButtonElement>(
      `[data-user-id="${target}"] button:enabled`,
    );
    (
      picker ??
      panel.current?.querySelector<HTMLElement>("h3, [role=alert] button")
    )?.focus();
  }, [active, loading]);

  function cancel() {
    if (!saving) review.cancel();
  }

  function close() {
    if (saving) return;
    if (active) cancel();
    else onClose();
  }

  async function confirmChange() {
    if (state.status !== "ready" || !canModify || submitting.current) return;
    const { change, preview } = state;
    const userId = change.person.user_id;
    const current = breakdown?.people.find(
      (person) => person.user_id === userId,
    );
    if (
      !current ||
      current.direct !== preview.direct ||
      current.effective !== preview.before ||
      current.source !== preview.before_source ||
      preview.proposed_direct !== change.proposed ||
      preview.published !== breakdown?.published
    ) {
      review.stale();
      return;
    }
    submitting.current = true;
    try {
      const saved = await save(
        change.proposed === null
          ? { kind: "remove", resourceId, userId }
          : { kind: "update", resourceId, userId, level: change.proposed },
      );
      if (!saved) {
        review.cancel();
        refresh();
      }
    } finally {
      submitting.current = false;
    }
  }

  const controls = active && {
    review: active,
    saving,
    canConfirm: canModify,
    onCancel: cancel,
    onRetry: review.retry,
    onConfirm: confirmChange,
  };
  const removing = active?.change.proposed === null;

  return (
    <Dialog open onClose={close} className="relative z-50">
      <DialogBackdrop className="fixed inset-0 bg-black/60" />
      <div className="fixed inset-0 flex items-center justify-center p-3 sm:p-5">
        <DialogPanel
          ref={panel}
          className="max-h-[90dvh] w-full max-w-3xl space-y-6 overflow-y-auto overscroll-contain rounded-lg border border-text-soft/60 bg-bg p-4 text-text shadow-soft sm:p-7"
        >
          <AccessHeader
            heading="Manage access"
            resource={{ type: "question", title }}
            onClose={onClose}
            disabled={saving}
          />
          {denied || !userData ? (
            <p role="alert">
              You cannot manage access to this question. Check your account and
              reopen the dialog.
            </p>
          ) : (
            <>
              <UserLookupProvider>
                <ResourceSharing
                  resourceType="question"
                  resourceIds={[resourceId]}
                  grants={grants ?? []}
                  disabled={disabled}
                  onShare={(payload) => save({ kind: "invite", payload })}
                />
              </UserLookupProvider>

              {!active && failure && (
                <p
                  role="alert"
                  className="rounded-md border border-warning-border bg-warning-muted p-3 text-sm"
                >
                  {failure.reason === "duplicate"
                    ? "Someone already has a role on this question. Use their role menu below to change it."
                    : failure.message}
                </p>
              )}
              {!active && (saving || success) && (
                <p role="status" className="text-sm font-medium">
                  {saving
                    ? "Saving changes…"
                    : removed
                      ? "Question permission removed."
                      : success}
                </p>
              )}
              {state.status === "stale" && (
                <p role="alert">
                  Permissions changed or are unavailable. Review the refreshed
                  roles before trying again.
                </p>
              )}
              {loading && (
                <p role="status" className="text-sm text-text-muted">
                  Loading people with access…
                </p>
              )}
              {readFailed && (
                <div role="alert" className="text-sm">
                  {sharing.inconsistent
                    ? "Permissions changed. Reload before making changes."
                    : sharing.breakdownError
                      ? "Could not load access details."
                      : "Could not load question permissions. Changes are disabled."}{" "}
                  <button
                    type="button"
                    onClick={refresh}
                    className="font-semibold text-accent underline"
                  >
                    {success ? "Reload" : "Retry"}
                  </button>
                </div>
              )}

              {breakdown && (
                <QuestionAccessList
                  owner={userData}
                  breakdown={breakdown}
                  disabled={disabled}
                  onReview={(person, proposed) => {
                    if (disabled) return;
                    focusTarget.current = person.user_id;
                    void review.begin(person, proposed);
                  }}
                  reviewUserId={active?.change.person.user_id}
                  reviewPanel={
                    controls &&
                    !removing && <QuestionRoleReview {...controls} />
                  }
                />
              )}
              {controls && removing && (
                <QuestionRemovalDialog {...controls} title={title} />
              )}
            </>
          )}
        </DialogPanel>
      </div>
    </Dialog>
  );
}
