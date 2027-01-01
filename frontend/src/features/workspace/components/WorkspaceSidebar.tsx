import { GoSidebarCollapse, GoSidebarExpand } from "react-icons/go";

import type { WorkspaceSection } from "../types";
import { WorkspaceLinks } from "./WorkspaceLinks";

type WorkspaceSidebarProps = {
  section?: WorkspaceSection;
  collapsed: boolean;
  onToggleCollapsed: () => void;
};

export default function WorkspaceSidebar({
  section,
  collapsed,
  onToggleCollapsed,
}: WorkspaceSidebarProps) {
  const Toggle = collapsed ? GoSidebarExpand : GoSidebarCollapse;
  const label = collapsed ? "Expand sidebar" : "Collapse sidebar";
  return (
    <aside
      className={`hidden shrink-0 rounded-lg border border-border bg-surface p-3 text-text transition-[width] lg:block ${collapsed ? "w-18" : "w-80"}`}
    >
      <nav className="flex flex-col gap-2" aria-label="Workspace">
        <button
          type="button"
          onClick={onToggleCollapsed}
          aria-expanded={!collapsed}
          aria-label={label}
          title={label}
          className="inline-flex size-10 self-end items-center justify-center rounded-md border border-border bg-surface-secondary text-text-muted hover:text-text focus-visible:outline-2 focus-visible:outline-accent"
        >
          <Toggle className="size-4" aria-hidden="true" />
        </button>
        <WorkspaceLinks section={section} collapsed={collapsed} sidebar />
      </nav>
    </aside>
  );
}
