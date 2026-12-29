import { useNavigate } from "react-router-dom";

import { TableBaseProvider } from "../../../../shared/table";
import { TableBaseView } from "../../../../shared/table/base/TableBaseView";
import { useQuestionBookmarks } from "../../bookmarks/questionBookmarksContext";
import { bookmarkedQuestions } from "../../tables/configs";
import { ReaderQuestionsToolbar } from "../../tables/reader/ReaderQuestionsToolbar";
export function BookmarkedQuestionsView() {
  const navigate = useNavigate();
  const { loading } = useQuestionBookmarks();

  return (
    <TableBaseProvider persistKey={bookmarkedQuestions.persistKey}>
      <section className="flex min-w-0 flex-col gap-4">
        <div>
          <h2 className="text-lg font-semibold text-text">
            Bookmarked Questions
          </h2>
          <p className="mt-1 text-sm text-text-muted">
            Questions you have bookmarked.
          </p>
        </div>
        <ReaderQuestionsToolbar />
        {loading ? (
          <div className="flex min-h-72 items-center justify-center text-sm font-medium text-text-muted">
            Loading bookmarks...
          </div>
        ) : (
          <TableBaseView
            config={bookmarkedQuestions}
            onRowSelect={(rowId, row) =>
              row.status === "published"
                ? navigate(`/questions/${rowId}`)
                : navigate(`/question_builder/questions/${rowId}/edit`)
            }
          />
        )}
      </section>
    </TableBaseProvider>
  );
}
