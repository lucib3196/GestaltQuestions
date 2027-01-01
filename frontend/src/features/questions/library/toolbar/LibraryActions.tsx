import { Menu, MenuButton, MenuItem, MenuItems } from "@headlessui/react";
import clsx from "clsx";
import { ChevronDown } from "lucide-react";

import { useTableBaseContext } from "../../../../shared/table";
import type { ToolBarActionsProps } from "../../../../shared/toolbar/types";

const buttonClass =
  "inline-flex min-h-10 items-center justify-center gap-2 rounded-md px-2 text-sm font-medium hover:bg-surface-secondary focus-visible:outline-2 focus-visible:outline-accent disabled:opacity-50";

export function LibraryActions<T extends string>({
  actions,
  actionHandlers,
  isActionDisabled,
}: ToolBarActionsProps<T>) {
  const count = useTableBaseContext((s) => s.selectedIds.length);
  const clear = useTableBaseContext((s) => s.clearSelectedIds);
  if (!count) return null;
  const visible = actions.filter(
    (a) => a.visible !== false && a.requiresSelection,
  );
  const primary = visible.filter((a) => a.placement === "primary");
  const overflow = visible.filter((a) => a.placement !== "primary");
  return (
    <div
      role="group"
      aria-label="Selection"
      className="flex flex-wrap items-center gap-2 rounded-md border border-accent/25 bg-accent/10 px-3 py-1.5 text-sm"
    >
      <span role="status" className="font-semibold">
        {count} selected
      </span>
      <button
        type="button"
        className={clsx(buttonClass, "mr-auto text-accent")}
        onClick={clear}
      >
        Clear selection
      </button>
      {primary.map((action) => {
        const Icon = action.icon;
        return (
          <button
            key={action.id}
            type="button"
            className={buttonClass}
            disabled={action.disabled || isActionDisabled?.(action)}
            onClick={actionHandlers[action.id]}
          >
            {Icon && <Icon aria-hidden="true" />}
            {action.label}
          </button>
        );
      })}
      {overflow.length > 0 && (
        <Menu>
          <MenuButton className={buttonClass}>
            More <ChevronDown className="size-4" aria-hidden="true" />
          </MenuButton>
          <MenuItems
            anchor="bottom end"
            className="z-50 grid max-h-[70dvh] max-w-[90vw] min-w-44 overflow-auto rounded-md border border-border-strong bg-surface-strong p-1 text-text shadow-soft [--anchor-gap:0.5rem]"
          >
            {overflow.map((action) => {
              const Icon = action.icon;
              return (
                <MenuItem
                  key={action.id}
                  disabled={action.disabled || isActionDisabled?.(action)}
                >
                  <button
                    type="button"
                    onClick={actionHandlers[action.id]}
                    className={clsx(
                      buttonClass,
                      "justify-start data-focus:bg-surface-secondary",
                      action.variant === "danger" &&
                        "text-red-700 dark:text-red-300",
                    )}
                  >
                    {Icon && <Icon aria-hidden="true" />}
                    {action.label}
                  </button>
                </MenuItem>
              );
            })}
          </MenuItems>
        </Menu>
      )}
    </div>
  );
}
