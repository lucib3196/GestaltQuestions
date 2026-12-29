import { useNavigate } from "react-router-dom";

import { TableBaseProvider } from "../../../../shared/table";
import { TableBaseView } from "../../../../shared/table/base/TableBaseView";
import type { QuestionCollectionRead } from "../../api";
import type { CollectionCapabilities } from "../access/types";
import { CollectionDetailEmpty } from "../components/CollectionDetailStates";
import { CollectionQuestionsEmptyState } from "../components/CollectionQuestionsEmptyState";
import { CollectionQuestionsToolbar } from "./CollectionQuestionsToolbar";
import { collectionQuestionTableConfig } from "./collectionQuestionTableConfig";

export function CollectionQuestionView({
  collection,
  capabilities,
  onAddQuestions,
  onCollectionChanged,
}: {
  collection: QuestionCollectionRead;
  capabilities: CollectionCapabilities;
  onAddQuestions: () => void;
  onCollectionChanged: () => void;
}) {
  const navigate = useNavigate();
  if (!collection?.id) {
    return <CollectionDetailEmpty />;
  }

  if (!collection.question_ids.length)
    return (
      <CollectionQuestionsEmptyState
        collectionTitle={collection.title}
        canAddQuestions={capabilities.canAddQuestions}
        onAddQuestions={onAddQuestions}
        onCreateQuestion={() =>
          navigate("/question_builder/questions/new", {
            state: { collectionId: collection.id },
          })
        }
      />
    );

  return (
    <TableBaseProvider
      persistKey={collectionQuestionTableConfig.persistKey}
      key={collection.id}
    >
      <div className="flex flex-col gap-2">
        <CollectionQuestionsToolbar
          collectionId={collection.id}
          canRemove={capabilities.canRemoveQuestions}
          onCollectionChanged={onCollectionChanged}
        />
        <TableBaseView
          config={collectionQuestionTableConfig}
          baseQuery={{ collection_id: collection.id }}
          onRowSelect={(rowId, row) => {
            row.status !== "published"
              ? navigate(`/question_builder/questions/${rowId}/edit`)
              : navigate(`/questions/${rowId}`);
          }}
        />
      </div>
    </TableBaseProvider>
  );
}
