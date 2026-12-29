import type { ReactNode } from "react";
import type { IconType } from "react-icons";

export type ToolBarActionVariant = "default" | "danger";
export type ToolBarActionPlacement = "primary" | "overflow";
// Metadat for the toolbar component
export type ToolBarActionConfig<TId extends string = string> = {
  id: TId;
  label: string;
  icon?: IconType;
  variant?: ToolBarActionVariant;
  requiresSelection?: boolean;
  placement?: ToolBarActionPlacement;
  visible?: boolean;
  disabled?: boolean;
  className?: string;
};

// Behavior when clicked
export type ToolBarActionHandler = () => void | Promise<void>;
export type ToolBarActionHandlers<TId extends string> = Record<
  TId,
  ToolBarActionHandler
>;

// Stateful anchor of UI
export type ToolBarActionPopoverRenderer<TId extends string> = (
  action: ToolBarActionConfig<TId>,
) => ReactNode;

export type ToolBarActionsProps<TId extends string> = {
  actions: readonly ToolBarActionConfig<TId>[];
  actionHandlers: ToolBarActionHandlers<TId>;
  isActionDisabled?: (_action: ToolBarActionConfig<TId>) => boolean;
  renderActionPopover?: ToolBarActionPopoverRenderer<TId>;
  variant?: "inline" | "toolbar";
  className?: string;
};
