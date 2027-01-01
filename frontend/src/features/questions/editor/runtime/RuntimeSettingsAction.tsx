import { SlidersHorizontal } from "lucide-react";
import { useState } from "react";

import {
  type DialogOptions,
  RuntimeSettingsDialog,
} from "./RuntimeSettingsDialog";

/** Mount settings on demand, even when no generator has been discovered. */
export function RuntimeSettingsAction({
  disabled,
  ...options
}: DialogOptions & { disabled: boolean }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        type="button"
        disabled={disabled}
        aria-haspopup="dialog"
        aria-label="Runtime settings"
        title="Runtime settings"
        onClick={() => setOpen(true)}
        className="inline-flex items-center gap-2 rounded-md p-2 text-text-muted hover:bg-surface-muted hover:text-text"
      >
        <SlidersHorizontal aria-hidden="true" className="size-4" />
        {!options.activeLanguage && "Runtime settings"}
      </button>
      {open && (
        <RuntimeSettingsDialog {...options} onClose={() => setOpen(false)} />
      )}
    </>
  );
}
