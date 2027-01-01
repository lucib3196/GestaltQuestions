import { useNavigate } from "react-router-dom";

import { TableBaseProvider } from "../../../../shared/table";
import { TableBaseView } from "../../../../shared/table/base/TableBaseView";
import { sharedByMe } from "../../tables/configs";
import { LibraryResults } from "../layout/LibraryResults";
import { ManageableQuestionsToolbar } from "../toolbar/ManageableQuestionsToolbar";

export function SharedByMeView() {
  const navigate = useNavigate();

  return (
    <TableBaseProvider persistKey={sharedByMe.persistKey}>
      <TableBaseView
        config={sharedByMe}
        renderResults={(props) => (
          <LibraryResults {...props} view="sharedByMe">
            <ManageableQuestionsToolbar sharedByMe />
          </LibraryResults>
        )}
        onRowSelect={(id) => navigate(`/question_builder/questions/${id}/edit`)}
      />
    </TableBaseProvider>
  );
}
