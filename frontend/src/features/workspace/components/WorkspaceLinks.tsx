import clsx from "clsx";
import { FolderKanban, LibraryBig } from "lucide-react";
import { Link } from "react-router-dom";

import { WORKSPACE_SIDEBAR_OPTIONS } from "../constants";
import type { WorkspaceSection } from "../types";

export function WorkspaceLinks({
  section,
  collapsed = false,
  sidebar = false,
}: {
  section?: WorkspaceSection;
  collapsed?: boolean;
  sidebar?: boolean;
}) {
  return WORKSPACE_SIDEBAR_OPTIONS.map(({ id, label, to }) => {
    const active = section === id;
    const Icon = id === "questions" ? LibraryBig : FolderKanban;
    return (
      <Link
        key={id}
        to={to}
        aria-current={active ? "page" : undefined}
        title={collapsed ? label : undefined}
        className={clsx(
          "flex min-h-10 items-center justify-center gap-2 rounded-md border text-sm font-semibold transition focus-visible:outline-2 focus-visible:outline-accent",
          sidebar ? "w-full py-3" : "flex-1 px-2 sm:flex-none sm:px-4",
          sidebar && !collapsed && "justify-start px-3",
          active
            ? "border-accent/40 bg-accent/15 text-text"
            : "border-border text-text-muted hover:bg-surface-secondary hover:text-text",
        )}
      >
        <Icon
          aria-hidden="true"
          className={clsx("size-4 shrink-0", active && "text-accent")}
        />
        <span className={collapsed ? "sr-only" : undefined}>{label}</span>
      </Link>
    );
  });
}
