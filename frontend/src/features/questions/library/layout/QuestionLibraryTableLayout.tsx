import { Plus } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

export function QuestionLibraryTableLayout({
  children,
}: {
  children: ReactNode;
}) {
  return (
    <section className="flex min-w-0 flex-col gap-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold sm:text-4xl">Questions</h1>
        <Link
          to="/question_builder/questions/new"
          className="inline-flex min-h-11 items-center gap-2 rounded-md bg-accent px-4 text-sm font-semibold text-bg hover:brightness-110 focus-visible:outline-2 focus-visible:outline-accent"
        >
          <Plus className="size-5" aria-hidden="true" />
          <span>
            New<span className="sr-only sm:not-sr-only"> question</span>
          </span>
        </Link>
      </header>
      {children}
    </section>
  );
}
