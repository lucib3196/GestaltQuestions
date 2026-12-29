import { ArrowLeft, ListChecks } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { TableBaseProvider } from "../../../shared/table";
import { TableBaseView } from "../../../shared/table/base/TableBaseView";
import { QuestionBookmarksProvider } from "../../questions/bookmarks/QuestionBookmarks";
import { publishedQuestions } from "../../questions/tables/configs";
import { ReaderQuestionsToolbar } from "../../questions/tables/reader/ReaderQuestionsToolbar";
import { CollectionHeroIcon } from "../detail/components/customization/CollectionHeroIcon";
import { useFetchCollection } from "../hooks";

export default function PublishedCollectionPage() {
  const { collectionId } = useParams<{ collectionId: string }>();
  return collectionId ? (
    <PublishedCollectionDetail key={collectionId} collectionId={collectionId} />
  ) : null;
}

function PublishedCollectionDetail({ collectionId }: { collectionId: string }) {
  const navigate = useNavigate();
  const { collection, loading, error } = useFetchCollection(
    collectionId,
    "public",
  );
  const questionCount = collection?.question_ids.length ?? 0;

  if (loading) {
    return (
      <div
        role="status"
        className="rounded-lg border border-border bg-surface p-5 text-sm text-text-muted"
      >
        Loading collection...
      </div>
    );
  }

  if (
    error ||
    !collectionId ||
    !collection ||
    collection.status !== "published"
  ) {
    return (
      <section className="rounded-lg border border-border bg-surface p-5">
        <p className="text-sm text-text-muted">
          {error ?? "This published collection could not be found."}
        </p>
        <Link
          to="/collections"
          className="mt-4 inline-flex items-center gap-2 text-sm font-semibold text-accent hover:underline"
        >
          <ArrowLeft className="size-4" aria-hidden="true" />
          Back to collections
        </Link>
      </section>
    );
  }

  return (
    <section className="flex min-h-0 min-w-0 flex-1 flex-col gap-5">
      <Link
        to="/collections"
        className="inline-flex w-fit items-center gap-2 text-sm font-semibold text-text-muted hover:text-text"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        Published collections
      </Link>

      <article className="rounded-lg border border-border bg-surface p-5 text-text shadow-soft sm:p-7">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-center">
          <CollectionHeroIcon customization={collection.customization} />
          <div>
            <h1 className="text-3xl font-semibold">{collection.title}</h1>
            <p className="mt-2 max-w-3xl text-sm text-text-muted">
              {collection.description?.trim() || "No description added yet."}
            </p>
          </div>
        </div>

        <div className="mt-8 border-t border-border pt-6">
          <h2 className="flex items-center gap-2 text-xl font-semibold">
            <ListChecks className="size-5" aria-hidden="true" />
            Questions ({questionCount})
          </h2>
        </div>
      </article>
      {questionCount === 0 ? (
        <p>This collection does not contain any published questions.</p>
      ) : (
        <QuestionBookmarksProvider>
          <TableBaseProvider persistKey={publishedQuestions.persistKey}>
            <ReaderQuestionsToolbar />
            <TableBaseView
              config={publishedQuestions}
              baseQuery={{ question_ids: collection.question_ids }}
              onRowSelect={(id) =>
                navigate("/questions/" + encodeURIComponent(id))
              }
            />
          </TableBaseProvider>
        </QuestionBookmarksProvider>
      )}
    </section>
  );
}
