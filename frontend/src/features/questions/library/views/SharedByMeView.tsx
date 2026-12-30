import { useNavigate } from "react-router-dom";

import { TableBaseProvider } from "../../../../shared/table";
import { TableBaseView } from "../../../../shared/table/base/TableBaseView";
import { sharedByMe } from "../../tables/configs";
import { ManageableQuestionsToolbar } from "../toolbar/ManageableQuestionsToolbar";

export function SharedByMeView() {
  const navigate = useNavigate();

  return (
    <TableBaseProvider persistKey={sharedByMe.persistKey}>
      <section className="flex min-w-0 flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-text">Shared by me</h2>
            <p className="mt-1 text-sm text-text-muted">
              Review and manage questions you have shared.
            </p>
          </div>
        </div>
        <ManageableQuestionsToolbar sharedByMe />
        <TableBaseView
          config={sharedByMe}
          onRowSelect={(rowId) =>
            navigate(`/question_builder/questions/${rowId}/edit`)
          }
        />
      </section>
    </TableBaseProvider>
  );
}
