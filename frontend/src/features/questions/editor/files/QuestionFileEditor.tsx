import type React from "react";

import { CodeEditor } from "../../../../shared/components/CodeEditor";
import { RuntimeOutput } from "../preview/RuntimeOutput";
import { useQuestionEditorContext } from "../store/context";
import FileDropDown from "./components/FileDropDown";
import QuestionFileToolBar from "./components/QuestionFileToolBar";
import { useActiveFilePreview, useEditableQuestionFiles } from "./hooks";
import { toEditorLanguage } from "./utils";

export default function QuestionFileEditor({ qid }: { qid: string }) {
  const { files, activeFile, loading, error } = useEditableQuestionFiles(qid);
  const selectFile = useQuestionEditorContext((s) => s.selectFile);
  const editFile = useQuestionEditorContext((s) => s.editFile);
  const preview = useActiveFilePreview(activeFile);

  if (!activeFile)
    return <div>{error ?? (loading ? "Loading" : "No active file")}</div>;

  let editorContent: React.ReactNode;

  // Handles the conversion if uploading pngs, pdfs etc

  if (preview.type === "image") {
    editorContent = (
      <img
        src={preview.url}
        alt={activeFile.filename}
        className="max-h-[70vh] w-full object-contain"
      />
    );
  } else if (preview.type === "pdf") {
    editorContent = (
      <iframe
        title={activeFile.filename}
        src={preview.url}
        className="h-[70vh] w-full"
      />
    );
  } else {
    editorContent = (
      <CodeEditor
        value={activeFile.content}
        setValue={(content) => editFile({ ...activeFile, content })}
        language={toEditorLanguage(activeFile.filename)}
      />
    );
  }

  return (
    <div className="flex h-full min-h-0 flex-col gap-3 text-text">
      <h2 className="text-sm font-semibold text-text">Source</h2>
      <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
        <FileDropDown
          files={files}
          activeFile={activeFile}
          setActive={(file) => selectFile(file.filename)}
        />
      </div>

      {error && <p role="alert">{error}</p>}
      <QuestionFileToolBar qid={qid} files={files} activeFile={activeFile} />

      <div className="min-h-0 flex-1 overflow-hidden rounded-lg border border-border-strong bg-code">
        {editorContent}
      </div>

      <RuntimeOutput />
    </div>
  );
}
