// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import QuestionFileToolBar from "../src/features/questions/editor/files/components/QuestionFileToolBar";
import { useEditableQuestionFiles } from "../src/features/questions/editor/files/hooks/useEditableQuestionFiles";
import { useQuestionEditorContext } from "../src/features/questions/editor/store/context";
import { QuestionEditorProvider } from "../src/features/questions/editor/store/QuestionEditorProvider";
import { deferred } from "./deferred";

const { readFiles, writeFile, user } = vi.hoisted(() => ({
  user: { getIdToken: vi.fn(async () => "token") },
  readFiles: vi.fn(),
  writeFile: vi.fn(),
}));
vi.mock("../src/features/auth", () => ({ useAuth: () => ({ user }) }));
vi.mock("../src/features/questions/api/questionsApi", () => ({
  default: { getQuestionFileData: readFiles, writeFile },
}));
vi.mock("../src/shared/components/UploadFile", () => ({
  ShowUploadedFiles: () => null,
  UploadFiles: () => null,
}));
vi.mock("../src/features/questions/hooks", async () => ({
  ...(await import("../src/features/questions/hooks/useQuestionFileData")),
  ...(await import("../src/features/questions/hooks/useSaveFile")),
  ...(await import("../src/features/questions/hooks/useCreateFile")),
  ...(await import("../src/features/questions/hooks/useDeleteFile")),
  ...(await import("../src/features/questions/hooks/useUploadFile")),
}));

const file = (filename: string, content: string) => ({
  filename,
  content,
  mime_type: "text/plain",
});
const saved = [file("one", "1"), file("two", "2")];
let host: globalThis.HTMLDivElement;
let root: Root;
function Source() {
  const { files, activeFile } = useEditableQuestionFiles("draft");
  const edit = useQuestionEditorContext((s) => s.editFile);
  const select = useQuestionEditorContext((s) => s.selectFile);
  const revision = useQuestionEditorContext((s) => s.sourceRevision);
  if (!activeFile) return null;
  return (
    <>
      <output>
        {revision}-{activeFile.filename}-{files.map((f) => f.content).join(",")}
      </output>
      <button
        onClick={() => {
          edit(file("one", "draft1"));
          edit(file("two", "draft2"));
          select("two");
        }}
      >
        Edit
      </button>
      <button onClick={() => edit(file("two", "newer"))}>Type</button>
      <QuestionFileToolBar qid="draft" files={files} activeFile={activeFile} />
    </>
  );
}
async function show(visible: boolean) {
  await act(async () =>
    root.render(
      <QuestionEditorProvider>{visible && <Source />}</QuestionEditorProvider>,
    ),
  );
}
async function click(label: string) {
  const button = Array.from(host.querySelectorAll("button")).find(
    (b) => b.textContent?.trim() === label,
  );
  expect(button).toBeDefined();
  await act(async () => button!.click());
}

beforeEach(async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  host = globalThis.document.createElement("div");
  root = createRoot(host);
  vi.clearAllMocks();
  readFiles.mockResolvedValue(saved);
  await show(true);
  await click("Edit");
});

afterEach(async () => {
  await act(async () => root.unmount());
  vi.unstubAllGlobals();
});

test("changing panes keeps both drafts and the active file in this session only", async () => {
  await show(false);
  await show(true);
  expect(host.querySelector("output")?.textContent).toBe("0-two-draft1,draft2");
  expect(
    globalThis.localStorage.getItem("question-editor-settings:v1"),
  ).not.toContain("draft1");
});
test("a failed save does not reload or advance the saved preview", async () => {
  writeFile.mockRejectedValueOnce(new Error("Write failed"));
  await click("Save & refresh preview");
  expect(host.textContent).toContain("Write failed");
  expect(readFiles).toHaveBeenCalledTimes(1);
  expect(host.querySelector("output")?.textContent).toBe("0-two-draft1,draft2");
});
test("saving one file preserves the other draft and typing during the save", async () => {
  const save = deferred<void>();
  writeFile.mockReturnValueOnce(save.promise);
  readFiles.mockResolvedValueOnce([saved[0], file("two", "draft2")]);
  await click("Save & refresh preview");
  expect(writeFile).toHaveBeenCalledWith("token", "draft", "two", "draft2");
  await click("Type");
  await act(async () => save.resolve());
  expect(host.querySelector("output")?.textContent).toBe("1-two-draft1,newer");
  expect(readFiles).toHaveBeenCalledTimes(2);
});
