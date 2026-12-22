import { useEffect, useMemo } from "react";

import { useQuestionFileData } from "../../../../hooks/developerQuestions";
import { useQuestionEditorContext } from "../../store/context";

/** Overlay session drafts on saved files without replacing newer edits on refresh. */
export function useEditableQuestionFiles(qid: string) {
  const revision = useQuestionEditorContext((s) => s.sourceRevision);
  const activeFilename = useQuestionEditorContext((s) => s.activeFilename);
  const drafts = useQuestionEditorContext((s) => s.drafts);
  const reconcileDrafts = useQuestionEditorContext((s) => s.reconcileDrafts);
  const { fileData, loading, error } = useQuestionFileData(qid, revision);

  useEffect(() => {
    reconcileDrafts(fileData);
  }, [fileData, reconcileDrafts]);

  const files = useMemo(
    () =>
      fileData.map((file) => {
        const draft = drafts.get(file.filename);
        return draft === undefined ? file : { ...file, content: draft };
      }),
    [fileData, drafts],
  );
  const activeFile =
    files.find((file) => file.filename === activeFilename) ?? files[0];
  return { files, activeFile, loading, error };
}
