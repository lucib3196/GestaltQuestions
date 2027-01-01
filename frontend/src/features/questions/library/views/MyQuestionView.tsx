import { useNavigate } from "react-router-dom";

import { TableBaseProvider } from "../../../../shared/table";
import { TableBaseView } from "../../../../shared/table/base/TableBaseView";
import { ownedQuestions } from "../../tables/configs";
import { LibraryResults } from "../layout/LibraryResults";
import { ManageableQuestionsToolbar } from "../toolbar/ManageableQuestionsToolbar";

export function MyQuestionsView() {
  const navigate = useNavigate();
  return (
    <TableBaseProvider persistKey={ownedQuestions.persistKey}>
      <TableBaseView
        config={ownedQuestions}
        renderResults={(props) => (
          <LibraryResults {...props} view="myQuestions">
            <ManageableQuestionsToolbar />
          </LibraryResults>
        )}
        onRowSelect={(id) => navigate(`/question_builder/questions/${id}/edit`)}
      />
    </TableBaseProvider>
  );
}
