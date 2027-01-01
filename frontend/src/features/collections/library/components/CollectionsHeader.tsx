import { Plus } from "lucide-react";

export type CollectionsHeaderProps = {
  onCreateCollection: () => void;
};

export default function CollectionsHeader({
  onCreateCollection,
}: CollectionsHeaderProps) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-2xl font-bold sm:text-4xl">Collections</h1>
      <button
        type="button"
        onClick={onCreateCollection}
        className="inline-flex min-h-11 items-center justify-center gap-2 rounded-md bg-accent px-4 text-sm font-semibold text-bg shadow-sm transition hover:bg-accent-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/40 focus-visible:ring-offset-2 focus-visible:ring-offset-surface"
      >
        <Plus className="size-5" aria-hidden="true" />
        <span>
          Create<span className="sr-only sm:not-sr-only"> collection</span>
        </span>
      </button>
    </header>
  );
}
