import { useNavigate } from "react-router-dom";

import { TableBaseProvider } from "../../../../shared/table";
import { TableBaseView } from "../../../../shared/table/base/TableBaseView";
import { ownedQuestions } from "../../tables/configs";
import { ManageableQuestionsToolbar } from "../toolbar/ManageableQuestionsToolbar";

export function MyQuestionsView() {
  const navigate = useNavigate();
  return (
    <TableBaseProvider persistKey={ownedQuestions.persistKey}>
      <section className="flex min-w-0 flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-text">My Questions</h2>
            <p className="mt-1 text-sm text-text-muted">
              Browse, edit, and share your questions.
            </p>
          </div>
        </div>
        <ManageableQuestionsToolbar />
        <TableBaseView
          config={ownedQuestions}
          onRowSelect={(rowId) =>
            navigate(`/question_builder/questions/${rowId}/edit`)
          }
        />
      </section>
    </TableBaseProvider>
  );
}
