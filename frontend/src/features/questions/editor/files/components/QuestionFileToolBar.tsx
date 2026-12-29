import { useCallback, useState } from "react";

import { Button } from "../../../../../shared/components/Button";
import {
  ShowUploadedFiles,
  UploadFiles,
} from "../../../../../shared/components/UploadFile";
import type { FilePayload } from "../../../../../shared/types/fileTypes";
import {
  useCreateFile,
  useDeleteFile,
  useSaveFile,
  useUploadFile,
} from "../../../hooks";
import { useQuestionEditorContext } from "../../store/context";

type QuestionFileToolBarProps = {
  qid: string;
  files: FilePayload[];
  activeFile: FilePayload;
};

export default function QuestionFileToolBar({
  qid,
  files,
  activeFile,
}: QuestionFileToolBarProps) {
  const refresh = useQuestionEditorContext((s) => s.refreshSource);
  const selectFile = useQuestionEditorContext((s) => s.selectFile);
  const discardDraft = useQuestionEditorContext((s) => s.discardDraft);
  const [showUpload, setShowUpload] = useState(false);
  const [userFiles, setUserFiles] = useState<globalThis.File[]>([]);

  const {
    saveFile,
    loading: isSaving,
    error: saveError,
  } = useSaveFile(refresh);
  const {
    createFile,
    loading: isCreating,
    error: createError,
  } = useCreateFile();
  const {
    deleteFile,
    loading: isDeleting,
    error: deleteError,
  } = useDeleteFile(() => {
    discardDraft(activeFile.filename);
    refresh();
  });
  const {
    uploadFile,
    loading: isUploading,
    error: uploadError,
  } = useUploadFile(() => {
    refresh();
    setShowUpload(false);
    setUserFiles([]);
  });
  const busy = isSaving || isCreating || isDeleting || isUploading;
  const handleSave = useCallback(async () => {
    await saveFile(qid, activeFile.filename, activeFile.content);
  }, [activeFile, qid, saveFile]);

  const handleCreateFile = useCallback(async () => {
    const rawName = globalThis.prompt("New filename (e.g. helper.py):", "");
    const filename = rawName?.trim();
    if (!filename) return;

    if (files.some((file) => file.filename === filename)) {
      globalThis.alert(`File "${filename}" already exists.`);
      return;
    }

    if (await createFile(qid, filename, "")) {
      selectFile(filename);
      refresh();
    }
  }, [createFile, files, qid, refresh, selectFile]);

  const handleDeleteFile = useCallback(async () => {
    if (globalThis.confirm('Delete "' + activeFile.filename + '"?'))
      await deleteFile(qid, activeFile.filename);
  }, [activeFile.filename, deleteFile, qid]);

  const handleFileSubmit = useCallback(async () => {
    if (userFiles.length && !busy) await uploadFile(qid, userFiles);
  }, [busy, qid, uploadFile, userFiles]);

  const handleRemoveQueuedFile = useCallback((index: number) => {
    setUserFiles((prev) => prev.filter((_, i) => i !== index));
  }, []);

  return (
    <>
      <div className="mb-3 flex flex-wrap items-end gap-3 rounded-md border border-border bg-surface p-3">
        <div className="flex flex-wrap items-center gap-2">
          <Button
            name={isSaving ? "Saving..." : "Save & refresh preview"}
            onClick={handleSave}
            disabled={busy}
            color="editorAction"
          />
          <Button
            name={isCreating ? "Creating..." : "New File"}
            onClick={handleCreateFile}
            disabled={busy}
            color="editorAction"
          />
          <Button
            name={isDeleting ? "Deleting..." : "Delete"}
            onClick={handleDeleteFile}
            disabled={busy}
            color="editorDanger"
          />
          <Button
            name="Upload Files"
            onClick={() => setShowUpload((prev) => !prev)}
            disabled={busy}
            color="editorAction"
          />
        </div>
        {[saveError, createError, deleteError, uploadError].map(
          (error, index) =>
            error && (
              <p
                key={index}
                role="alert"
                className="w-full text-sm text-warning"
              >
                {error}
              </p>
            ),
        )}
      </div>

      {showUpload && (
        <div className="mb-3 grid gap-3 rounded-lg border border-border bg-surface p-3 shadow-soft lg:grid-cols-[minmax(260px,0.6fr)_1fr]">
          <ShowUploadedFiles
            files={userFiles}
            onSubmit={handleFileSubmit}
            onRemove={handleRemoveQueuedFile}
            variant="editorPanel"
          />

          <UploadFiles
            variant="editorDropzone"
            size="full"
            accept="any"
            message="Upload code, images, PDFs up to 10MB each"
            onFilesSelected={(files) =>
              setUserFiles((prev) => [...prev, ...files])
            }
          />
        </div>
      )}
    </>
  );
}
