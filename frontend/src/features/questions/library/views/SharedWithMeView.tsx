import { useNavigate } from "react-router-dom";

import { TableBaseProvider } from "../../../../shared/table";
import { TableBaseView } from "../../../../shared/table/base/TableBaseView";
import { useAuth } from "../../../auth";
import { sharedWithMe } from "../../tables/configs";
import { ReaderQuestionsToolbar } from "../../tables/reader/ReaderQuestionsToolbar";

export function SharedWithMeView() {
  const navigate = useNavigate();
  const { user } = useAuth();

  return (
    <TableBaseProvider key={user?.uid} persistKey={sharedWithMe.persistKey}>
      <section className="flex min-w-0 flex-col gap-4">
        <div>
          <h2 className="text-lg font-semibold text-text">Shared with me</h2>
          <p className="mt-1 text-sm text-text-muted">
            Questions shared with you individually or through collections.
          </p>
        </div>
        <ReaderQuestionsToolbar />

        <TableBaseView
          config={sharedWithMe}
          onRowSelect={(rowId) =>
            navigate(`/question_builder/questions/${rowId}/edit`)
          }
        />
      </section>
    </TableBaseProvider>
  );
}
