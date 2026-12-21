import type React from "react";
import { useCallback, useState } from "react";

import { CodeEditor } from "../../../components/CodeEditor";
import { useQuestionFileData } from "../../../hooks/developerQuestions";
import { useQuestionInstance } from "../../QuestionEngine/instance";
import { RuntimeOutput } from "../preview/RuntimeOutput";
import FileDropDown from "./components/FileDropDown";
import QuestionFileToolBar from "./components/QuestionFileToolBar";
import {
  useActiveFilePreview,
  useActiveQuestionFile,
  useEditableQuestionFiles,
} from "./hooks";
import { toEditorLanguage } from "./utils";

type QuestionFileEditorBaseProps = {
  qid: string;
};

function QuestionFileEditorBase({ qid }: QuestionFileEditorBaseProps) {
  const [refreshKey, setRefreshKey] = useState(0);
  const refreshQuestions = useQuestionInstance((s) => s.setRefreshKey);
  const refreshFiles = useCallback(() => {
    setRefreshKey((key) => key + 1);
    refreshQuestions();
  }, [refreshQuestions]);
  const { fileData } = useQuestionFileData(qid, refreshKey);

  const { files, setFiles, updateFileContent } =
    useEditableQuestionFiles(fileData);
  const { activeFile, setActiveFile, loading } = useActiveQuestionFile(files);
  const preview = useActiveFilePreview(activeFile);

  if (loading) return <div>Loading</div>;

  if (!activeFile) return <div>No active file</div>;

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
        setValue={(content) => updateFileContent(activeFile.filename, content)}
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
          setActive={setActiveFile}
        />
      </div>

      <QuestionFileToolBar
        qid={qid}
        files={files}
        activeFile={activeFile}
        setFiles={setFiles}
        setActiveFile={setActiveFile}
        onRefresh={refreshFiles}
      />

      <div className="min-h-0 flex-1 overflow-hidden rounded-lg border border-border-strong bg-code">
        {editorContent}
      </div>

      <RuntimeOutput />
    </div>
  );
}

type QuestionFileEditorProps = {
  qid: string;
};

export default function QuestionFileEditor({ qid }: QuestionFileEditorProps) {
  return <QuestionFileEditorBase qid={qid} />;
}
