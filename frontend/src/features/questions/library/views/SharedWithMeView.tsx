import { useNavigate } from "react-router-dom";

import { TableBaseProvider } from "../../../../shared/table";
import { TableBaseView } from "../../../../shared/table/base/TableBaseView";
import { useAuth } from "../../../auth";
import { sharedWithMe } from "../../tables/configs";
import { ReaderQuestionsToolbar } from "../../tables/reader/ReaderQuestionsToolbar";
import { LibraryResults } from "../layout/LibraryResults";

export function SharedWithMeView() {
  const navigate = useNavigate();
  const { user } = useAuth();

  return (
    <TableBaseProvider key={user?.uid} persistKey={sharedWithMe.persistKey}>
      <TableBaseView
        config={sharedWithMe}
        renderResults={(props) => (
          <LibraryResults {...props} view="sharedWithMe">
            <ReaderQuestionsToolbar library />
          </LibraryResults>
        )}
        onRowSelect={(id) => navigate(`/question_builder/questions/${id}/edit`)}
      />
    </TableBaseProvider>
  );
}
