import {
  Description,
  Dialog,
  DialogBackdrop,
  DialogPanel,
  DialogTitle,
} from "@headlessui/react";

import { accessLabels } from "../components/accessLevels";
import type { GrantRecipientRead } from "../types";

type ConfirmRemovalDialogProps = {
  recipient: GrantRecipientRead;
  title: string;
  onConfirm: () => void;
  onCancel: () => void;
};

export function ConfirmRemovalDialog({
  recipient,
  title,
  onConfirm,
  onCancel,
}: ConfirmRemovalDialogProps) {
  const name =
    [recipient.first_name, recipient.last_name].filter(Boolean).join(" ") ||
    recipient.email;
  return (
    <Dialog
      open
      onClose={onCancel}
      role="alertdialog"
      className="relative z-[70]"
    >
      <DialogBackdrop className="fixed inset-0 bg-black/60" />
      <div className="fixed inset-0 flex items-center justify-center p-4">
        <DialogPanel className="max-h-[90dvh] w-full max-w-md space-y-4 overflow-y-auto rounded-lg border border-border-strong bg-bg p-5 text-text shadow-soft">
          <DialogTitle className="text-lg font-bold">
            Remove permission?
          </DialogTitle>
          <Description className="wrap-anywhere text-sm leading-6">
            Remove {name}’s {accessLabels[recipient.access_level]} role on{" "}
            <strong>{title}</strong>?
          </Description>
          <div className="flex flex-wrap justify-end gap-3 text-sm font-semibold">
            <button
              type="button"
              data-autofocus
              onClick={onCancel}
              className="rounded-md px-4 py-2 text-text-muted hover:bg-surface-secondary hover:text-text focus-visible:outline-accent"
            >
              Cancel
            </button>
            <button
              type="button"
              onClick={onConfirm}
              className="rounded-md bg-red-700 px-4 py-2 text-white hover:bg-red-800"
            >
              Remove permission
            </button>
          </div>
        </DialogPanel>
      </div>
    </Dialog>
  );
}
