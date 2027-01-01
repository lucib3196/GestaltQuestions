import { Box, MessageCircle } from "lucide-react";
import { useState } from "react";
import { Link, NavLink, Outlet, useMatch } from "react-router-dom";

import { WorkspaceLinks } from "./components/WorkspaceLinks";
import WorkspaceSidebar from "./components/WorkspaceSidebar";

const navLinkClassName = ({ isActive }: { isActive: boolean }) =>
  isActive
    ? "rounded-md border border-border-strong bg-surface-strong px-3 py-1.5 text-sm"
    : "rounded-md border border-border px-3 py-1.5 text-sm text-text-muted hover:text-text";

const workspaceLocations = [
  {
    title: "New Question",
    to: "/question_builder/questions/new",
  },
  {
    title: "Component Playground",
    to: "/question_builder/playground",
  },
  {
    title: "Chat",
    to: "/question_builder/chat",
    end: true,
  },
];

export function WorkspaceLayout() {
  const isQuestionEditor = Boolean(
    useMatch("/question_builder/questions/:qid/edit"),
  );
  const [sidebarPreference, setSidebarPreference] = useState<boolean | null>(
    null,
  );
  const sidebarCollapsed = sidebarPreference ?? isQuestionEditor;

  const index = useMatch("/question_builder");
  const questions = useMatch("/question_builder/questions");
  const collections = useMatch("/question_builder/collections");
  const inQuestions = useMatch("/question_builder/questions/*");
  const inCollections = useMatch("/question_builder/collections/*");
  const section =
    index || inQuestions
      ? "questions"
      : inCollections
        ? "collections"
        : undefined;

  if (index || questions || collections) {
    return (
      <div className="mx-auto min-w-0 max-w-7xl space-y-5 text-text">
        <nav
          aria-label="Workspace"
          className="flex flex-wrap items-center gap-2 border-b border-border-strong pb-3 text-sm text-text-muted"
        >
          <span className="mr-3 hidden font-semibold md:inline">Workspace</span>
          <WorkspaceLinks section={section} />
          <div className="flex w-full flex-wrap items-center gap-4 sm:ml-auto sm:w-auto">
            <Link
              className="inline-flex min-h-10 items-center gap-2 hover:text-text focus-visible:outline-accent"
              to="/question_builder/playground"
            >
              <Box className="size-4" aria-hidden="true" /> Component Playground
            </Link>
            <Link
              className="inline-flex min-h-10 items-center gap-2 hover:text-text focus-visible:outline-accent"
              to="/question_builder/chat"
            >
              <MessageCircle className="size-4" aria-hidden="true" /> Chat
            </Link>
          </div>
        </nav>
        <Outlet />
      </div>
    );
  }

  return (
    <div className="space-y-5 text-text">
      <header
        className={
          isQuestionEditor
            ? "flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-surface px-4 py-2"
            : "rounded-lg border border-border bg-surface px-5 py-4 shadow-soft"
        }
      >
        <h1 className="text-xl font-semibold">Workspace</h1>
        {!isQuestionEditor && (
          <p className="mt-1 max-w-3xl text-sm text-text-muted">
            Build from scratch, browse your questions, edit existing ones, or
            explore component markup.
          </p>
        )}

        <nav
          className={
            isQuestionEditor
              ? "flex flex-wrap gap-2"
              : "mt-4 flex flex-wrap gap-2"
          }
        >
          {workspaceLocations.map(({ title, to, end }) => (
            <NavLink key={to} to={to} end={end} className={navLinkClassName}>
              {title}
            </NavLink>
          ))}
        </nav>
      </header>

      <nav aria-label="Workspace" className="flex flex-wrap gap-2 lg:hidden">
        <WorkspaceLinks section={section} />
      </nav>
      <div className="flex min-h-0 flex-row gap-2">
        <WorkspaceSidebar
          section={section}
          collapsed={sidebarCollapsed}
          onToggleCollapsed={() => setSidebarPreference(!sidebarCollapsed)}
        />
        <section className="min-w-0 flex-1">
          <Outlet />
        </section>
      </div>
    </div>
  );
}
