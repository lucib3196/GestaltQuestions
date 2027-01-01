import {
  Description,
  Dialog,
  DialogBackdrop,
  DialogPanel,
  DialogTitle,
} from "@headlessui/react";

import { accessLabels } from "../../access/components/accessLevels";
import { QuestionRoleReview, type ReviewProps } from "./QuestionRoleReview";

export function QuestionRemovalDialog({
  title,
  ...props
}: ReviewProps & { title: string }) {
  const { person } = props.review.change;
  if (!person.direct) return null;
  const name = person.name.trim() || "Unnamed collaborator";
  const losesAccess =
    props.review.status === "ready" && props.review.preview.outcome === "none";
  return (
    <Dialog
      open
      onClose={props.onCancel}
      role="alertdialog"
      className="relative z-[70]"
    >
      <DialogBackdrop className="fixed inset-0 bg-black/60" />
      <div className="fixed inset-0 flex items-center justify-center p-4">
        <DialogPanel className="max-h-[90dvh] w-full max-w-md space-y-4 overflow-y-auto rounded-lg border border-border-strong bg-bg p-5 text-text shadow-soft">
          <DialogTitle className="text-lg font-bold">
            Remove permission?
          </DialogTitle>
          <Description
            aria-live="polite"
            className="wrap-anywhere text-sm leading-6"
          >
            {losesAccess ? (
              <>
                {name} will lose access to <strong>{title}</strong>.
              </>
            ) : (
              <>
                Remove {name}’s {accessLabels[person.direct]} role on{" "}
                <strong>{title}</strong>?
              </>
            )}
          </Description>
          <QuestionRoleReview {...props} />
        </DialogPanel>
      </div>
    </Dialog>
  );
}
