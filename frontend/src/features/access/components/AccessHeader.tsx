import { DialogTitle } from "@headlessui/react";
import { File, Folder, Users, X } from "lucide-react";

import type { ResourceType } from "../types";

type AccessHeaderProps = {
  heading: string;
  resource?: { title: string; type: ResourceType };
  onClose: () => void;
  disabled: boolean;
};

export function AccessHeader({
  heading,
  resource,
  onClose,
  disabled,
}: AccessHeaderProps) {
  const Icon = resource?.type === "collection" ? Folder : File;
  return (
    <header className="space-y-4 border-b border-border-strong pb-4">
      <div className="flex items-center justify-between gap-3">
        <DialogTitle className="flex items-center gap-3 text-xl font-bold sm:text-2xl">
          <Users
            className="size-6 shrink-0 text-accent sm:size-7"
            aria-hidden="true"
          />
          {heading}
        </DialogTitle>
        <button
          type="button"
          disabled={disabled}
          onClick={onClose}
          aria-label="Close sharing dialog"
          className="rounded-md p-2 text-text-muted hover:bg-surface-secondary hover:text-text focus-visible:outline-accent"
        >
          <X className="size-5" aria-hidden="true" />
        </button>
      </div>
      {resource && (
        <div className="flex items-center gap-3">
          <Icon className="size-5 shrink-0" aria-hidden="true" />
          <span className="min-w-0 wrap-anywhere font-semibold">
            {resource.title}
          </span>
          <span className="shrink-0 rounded-full border border-border bg-surface-secondary px-2.5 py-0.5 text-xs capitalize text-text-muted">
            {resource.type}
          </span>
        </div>
      )}
    </header>
  );
}
