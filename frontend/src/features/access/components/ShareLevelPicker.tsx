import {
  Menu,
  MenuButton,
  MenuItem,
  MenuItems,
  MenuSeparator,
} from "@headlessui/react";
import clsx from "clsx";
import {
  Check,
  ChevronDown,
  Eye,
  Pencil,
  ShieldCheck,
  UserMinus,
} from "lucide-react";

import type { ResourceType, ShareableAccessLevel } from "../types";
import {
  accessDescriptions,
  accessLabels,
  editableAccessLevels,
} from "./accessLevels";

const icons = { view: Eye, edit: Pencil, full: ShieldCheck };

type ShareLevelPickerProps = {
  resourceType: ResourceType;
  value: ShareableAccessLevel;
  label: string;
  onChange: (level: ShareableAccessLevel) => void;
  onRemove?: () => void;
  removeLabel?: string;
  variant?: "default" | "ghost";
  disabled: boolean;
};

export function ShareLevelPicker({
  resourceType,
  value,
  label,
  onChange,
  onRemove,
  removeLabel = "Remove direct access",
  disabled,
  variant = "default",
}: ShareLevelPickerProps) {
  return (
    <Menu>
      <MenuButton
        disabled={disabled}
        aria-label={`${label}: ${accessLabels[value]}`}
        className={clsx(
          "group inline-flex h-10 items-center justify-between gap-2 rounded-md px-3 text-sm font-semibold text-text hover:bg-surface-secondary focus-visible:outline-2 focus-visible:outline-accent data-open:ring-2 data-open:ring-accent disabled:opacity-60",
          variant === "default"
            ? "min-w-32 border border-text-soft/60"
            : "shrink-0",
        )}
      >
        {accessLabels[value]}
        <ChevronDown
          aria-hidden="true"
          className="size-4 group-data-open:rotate-180"
        />
      </MenuButton>
      <MenuItems
        anchor={{ to: "bottom end", gap: 6, padding: 12 }}
        portal
        modal={false}
        className="z-[60] w-84 max-w-[calc(100vw-1.5rem)] overflow-y-auto overscroll-contain rounded-md border border-border-strong bg-bg text-text shadow-soft outline-none"
      >
        <div className="bg-surface-secondary py-1">
          {editableAccessLevels.map((level) => {
            const Icon = icons[level];
            return (
              <MenuItem key={level}>
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => {
                    if (level !== value) onChange(level);
                  }}
                  className={clsx(
                    "flex w-full items-center gap-3 px-4 py-2 text-left data-focus:bg-accent/25",
                    level === value && "bg-accent/15",
                  )}
                >
                  <Icon aria-hidden="true" className="size-5 shrink-0" />
                  <span className="flex-1">
                    <span className="block text-sm font-semibold">
                      {accessLabels[level]}
                    </span>
                    <span className="block text-xs leading-4 text-text-muted">
                      {accessDescriptions[resourceType][level]}
                    </span>
                  </span>
                  {level === value && (
                    <Check
                      className="size-5 shrink-0 text-accent"
                      aria-label="Current role"
                    />
                  )}
                </button>
              </MenuItem>
            );
          })}
          {onRemove && (
            <>
              <MenuSeparator className="mx-3 my-1 h-px bg-border-strong" />
              <MenuItem>
                <button
                  type="button"
                  disabled={disabled}
                  onClick={onRemove}
                  className="flex w-full items-center gap-3 px-4 py-3 text-sm font-semibold text-red-700 data-focus:bg-red-500/10 dark:text-red-300"
                >
                  <UserMinus aria-hidden="true" className="size-5" />
                  {removeLabel}
                </button>
              </MenuItem>
            </>
          )}
        </div>
      </MenuItems>
    </Menu>
  );
}
