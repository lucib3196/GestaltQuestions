import { MessageCircle } from "lucide-react";
import { Link, Outlet, useMatch } from "react-router-dom";

import { WorkspaceLinks } from "./components/WorkspaceLinks";

export function WorkspaceLayout() {
  const index = useMatch("/question_builder");
  const inQuestions = useMatch("/question_builder/questions/*");
  const inCollections = useMatch("/question_builder/collections/*");
  const section =
    index || inQuestions
      ? "questions"
      : inCollections
        ? "collections"
        : undefined;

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
