import { useNavigate } from "react-router-dom";

import { TableBaseProvider } from "../../../../shared/table";
import { TableBaseView } from "../../../../shared/table/base/TableBaseView";
import { useQuestionBookmarks } from "../../bookmarks/questionBookmarksContext";
import { bookmarkedQuestions } from "../../tables/configs";
import { ReaderQuestionsToolbar } from "../../tables/reader/ReaderQuestionsToolbar";
import { LibraryResults } from "../layout/LibraryResults";

export function BookmarkedQuestionsView() {
  const navigate = useNavigate();
  const { loading } = useQuestionBookmarks();

  return (
    <TableBaseProvider persistKey={bookmarkedQuestions.persistKey}>
      {loading ? (
        <p role="status">Loading bookmarks…</p>
      ) : (
        <TableBaseView
          config={bookmarkedQuestions}
          renderResults={(props) => (
            <LibraryResults {...props} view="bookmarks">
              <ReaderQuestionsToolbar library />
            </LibraryResults>
          )}
          onRowSelect={(id, row) =>
            row.status === "published"
              ? navigate(`/questions/${id}`)
              : navigate(`/question_builder/questions/${id}/edit`)
          }
        />
      )}
    </TableBaseProvider>
  );
}
