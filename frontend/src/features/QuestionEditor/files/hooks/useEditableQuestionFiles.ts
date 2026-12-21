import { useCallback, useEffect, useState } from "react";

import type { FilePayload } from "../../../../types/fileTypes";

export function useEditableQuestionFiles(sourceFiles: FilePayload[]) {
  const [files, setFiles] = useState<FilePayload[]>([]);

  useEffect(() => {
    setFiles(sourceFiles);
  }, [sourceFiles]);

  const updateFileContent = useCallback((filename: string, content: string) => {
    setFiles((prev) =>
      prev.map((file) =>
        file.filename === filename ? { ...file, content } : file,
      ),
    );
  }, []);

  return {
    files,
    setFiles,
    updateFileContent,
  };
}
