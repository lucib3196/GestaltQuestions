// @vitest-environment jsdom
import { act, type ReactNode, StrictMode } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { QuestionAccessContext } from "../src/features/questions/editor/access/context";
import { useEditorQuestionController } from "../src/features/questions/editor/controllers/useEditorQuestionController";
import { useQuestionEditorContext } from "../src/features/questions/editor/store/context";
import { QuestionEditorProvider } from "../src/features/questions/editor/store/QuestionEditorProvider";
import { QuestionEditorViewControls } from "../src/features/questions/editor/view-controls/QuestionEditorViewControls";
import {
  QuestionInstanceProvider,
  type QuestionInstanceStore,
  useQuestionInstance,
} from "../src/features/questions/engine/instance";
import QuestionHTMLToReact from "../src/features/questions/engine/render/QuestionHtmlToReact";
import QuestionView from "../src/features/questions/engine/view/QuestionView";
import { usePublicQuestionController } from "../src/features/questions/published/controllers/usePublicQuestionController";
import { QuestionRuntimeApi } from "../src/features/questions/runtime";
import { deferred } from "./deferred";

const { get, post, put, getIdToken, useAuth } = vi.hoisted(() => {
  const getIdToken = vi.fn();
  const user = { getIdToken };
  return {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    getIdToken,
    useAuth: vi.fn(() => ({ user })),
  };
});
vi.mock("../src/shared/api/client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../src/shared/api/client")>()),
  default: { get, post, put },
}));
vi.mock("../src/features/auth", () => ({ useAuth }));
vi.mock("../src/config/apiConfig", () => ({
  questionAPIURL: "https://api.example.test",
}));
vi.mock("better-react-mathjax", () => ({
  MathJax: ({ children }: { children: ReactNode }) => children,
}));

const bundle = {
  instance: "a",
  question_html: "<p>Prompt</p>",
  qmeta: { title: "Question", storage_path: "root/" },
  logs: ["result"],
};
const runtimes = [
  { language: "python", enabled: true, is_default: true },
  { language: "javascript", enabled: true },
  { language: "python", enabled: false },
];
let host: globalThis.HTMLDivElement;
let root: Root;
let instance: QuestionInstanceStore;

function Observe() {
  instance = useQuestionInstance((s) => s);
  return null;
}

async function render(content: ReactNode) {
  await act(async () => {
    root.render(
      <StrictMode>
        <QuestionInstanceProvider>
          <Observe />
          {content}
        </QuestionInstanceProvider>
      </StrictMode>,
    );
  });
}

beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  host = globalThis.document.createElement("div");
  root = createRoot(host);
  vi.clearAllMocks();
  getIdToken.mockResolvedValue("token");
  get.mockResolvedValue({ data: runtimes });
  post.mockResolvedValue({ data: bundle });
});

afterEach(async () => {
  await act(async () => root.unmount());
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

function Public() {
  const { toggle, runtimeListError } = usePublicQuestionController("a/b");
  return (
    <>
      <button onClick={() => toggle.onChange("javascript")}>
        {toggle.options.join(",")}
      </button>
      {runtimeListError}
    </>
  );
}

function Editor({ preview = false }: { preview?: boolean }) {
  useEditorQuestionController("draft");
  const refresh = useQuestionEditorContext((s) => s.refreshSource);
  return (
    <>
      <button onClick={refresh}>Save</button>
      {preview && <QuestionView solutionInDialog />}
    </>
  );
}

test("public discovery and execution start independently without reading auth, even in Strict Mode", async () => {
  const list = deferred<unknown>();
  get.mockReturnValueOnce(list.promise);
  await render(<Public />);
  expect(get).toHaveBeenCalledExactlyOnceWith(
    "/public/questions/a%2Fb/runtimes/",
    { signal: expect.anything() },
  );
  expect(post).toHaveBeenCalledExactlyOnceWith(
    "/public/questions/a%2Fb/runtimes/execute",
    undefined,
    { params: undefined, signal: expect.anything() },
  );
  expect(instance.runtime?.instance).toBe("a");
  expect(useAuth).not.toHaveBeenCalled();
  await act(async () => list.resolve({ data: runtimes }));
  expect(host.textContent).toBe("python,javascript");
  expect(post).toHaveBeenCalledTimes(1);
  await act(async () => host.querySelector("button")!.click());
  expect(post.mock.lastCall?.[2].params).toEqual({ language: "javascript" });
  expect(get).toHaveBeenCalledTimes(1);
});

test("editor runs saved drafts without a preview and remounting the preview does not execute again", async () => {
  const editor = (preview: boolean) => (
    <QuestionEditorProvider>
      <Editor preview={preview} />
    </QuestionEditorProvider>
  );
  await render(editor(false));
  const headers = { Authorization: "Bearer token" };
  expect(get).toHaveBeenCalledExactlyOnceWith("/questions/draft/runtimes/", {
    headers,
    params: { include_disabled: false },
    signal: expect.anything(),
  });
  expect(post).toHaveBeenCalledExactlyOnceWith(
    "/questions/draft/runtimes/execute",
    undefined,
    { headers, params: undefined, signal: expect.anything() },
  );
  post.mockResolvedValueOnce({
    data: { ...bundle, instance: "b", logs: ["saved"] },
  });
  await act(async () => host.querySelector("button")!.click());
  expect(instance.runtime?.logs).toEqual(["saved"]);
  await render(editor(true));
  expect(host.textContent).toContain("Prompt");
  await render(editor(false));
  expect(post).toHaveBeenCalledTimes(2);
});

test("superseded runs cannot replace a later variant even if the response ignores cancellation", async () => {
  const first = deferred<unknown>();
  post.mockReturnValueOnce(first.promise);
  await render(<Public />);
  const signal = post.mock.calls[0][2].signal;
  await act(async () => instance.requestRun());
  expect(signal.aborted).toBe(true);
  await act(async () =>
    first.resolve({ data: { ...bundle, instance: "stale" } }),
  );
  expect(instance.runtime?.instance).toBe("a");
  expect(instance.status).toBe("ready");
});

test("discovery failure does not prevent default execution", async () => {
  get.mockRejectedValueOnce(new Error("No runtimes"));
  await render(<Public />);
  expect(host.textContent).toContain("No runtimes");
  expect(instance.status).toBe("ready");
});

test("token errors never fall back to public endpoints", async () => {
  getIdToken.mockRejectedValue(new Error("expired"));
  await render(
    <QuestionEditorProvider>
      <Editor />
    </QuestionEditorProvider>,
  );
  expect(instance.executionError).toBe("expired");
  expect(post).not.toHaveBeenCalled();
  expect(get).not.toHaveBeenCalled();
});

test("switching away during token retrieval prevents an authenticated request", async () => {
  const token = deferred<string>();
  getIdToken.mockReturnValue(token.promise);
  await render(
    <QuestionEditorProvider>
      <Editor />
    </QuestionEditorProvider>,
  );
  await render(null);
  await act(async () => token.resolve("late"));
  expect(post).not.toHaveBeenCalled();
  expect(get).not.toHaveBeenCalled();
});

test("failed generation preserves the attempt until a successful replacement resets it", async () => {
  await render(<Public />);
  post.mockRejectedValueOnce(new Error("runner failed"));
  await act(async () => {
    instance.setUserAnswers("x", "2", "number");
    instance.setCorrectAnswer("x", 2);
    instance.submitAnswers();
    instance.setShowSolution();
    instance.requestRun();
  });
  expect(instance).toMatchObject({
    executionError: "runner failed",
    hasSubmitted: true,
    showSolution: true,
    userAnswers: { x: "2" },
  });
  await act(async () => instance.requestRun());
  expect(instance).toMatchObject({
    executionError: null,
    hasSubmitted: false,
    showSolution: false,
  });
  expect(instance.userAnswers).toEqual({});
  expect(instance.correctAnswers).toEqual({});
  expect(instance.answerKinds).toEqual({});
});

test("nested custom components, formatted choices and self-closing inputs survive sanitization", async () => {
  await render(
    <QuestionHTMLToReact
      html={
        '<pl-question-panel><div><pl-number-input-fixed answers-name="n" label="N" correct-answer-fixed="2"/><pl-multiple-choice answers-name="q" multiple randomize="false"><pl-answer correct><b>First</b></pl-answer><pl-answer>Second</pl-answer></pl-multiple-choice></div><script>void 0</script></pl-question-panel>'
      }
    />,
  );
  expect(host.querySelector("script")).toBeNull();
  expect(host.querySelector("label")?.textContent).toBe("N");
  expect(instance.correctAnswers).toEqual({ n: "2", q: ["First"] });
  const choices = host.querySelectorAll<globalThis.HTMLInputElement>(
    'input[type="checkbox"]',
  );
  expect(choices).toHaveLength(2);
  await act(async () => choices[0].click());
  expect(instance.userAnswers.q).toEqual(["First"]);
  expect(instance.answerKinds.q).toBe("unordered");
});

test("invalid and duplicate keys report a diagnostic and recover with corrected markup", async () => {
  vi.spyOn(globalThis.console, "error").mockImplementation(() => {});
  await render(<QuestionHTMLToReact html="<pl-number-input />" />);
  expect(host.textContent).toContain("requires answers-name");
  await render(
    <QuestionHTMLToReact
      html={
        '<pl-number-input answers-name="a"/><pl-symbolic-input answers-name="a"/>'
      }
    />,
  );
  expect(host.textContent).toContain("Duplicate answers-name");
  await render(<QuestionHTMLToReact html="<p>Recovered</p>" />);
  expect(host.textContent).toBe("Recovered");
});

test("Parsons includes distractors in the submission and restores the exact order after remount", async () => {
  const content = (
    <QuestionHTMLToReact
      html={
        '<pl-parsons-sequential answers-name="steps"><pl-item seq="2">B</pl-item><pl-item seq="1">A</pl-item><pl-item dist="t" seq="1">C</pl-item></pl-parsons-sequential>'
      }
    />
  );
  await render(content);
  expect(instance.correctAnswers.steps).toEqual(["seq-1", "seq-2"]);
  for (let i = 0; i < 3; i++)
    await act(async () =>
      host
        .querySelector<globalThis.HTMLButtonElement>(
          '[aria-label="Add step to answer"]',
        )!
        .click(),
    );
  const answer = instance.userAnswers.steps;
  expect(answer).toHaveLength(3);
  expect(instance.answerKinds.steps).toBe("ordered");
  await render(null);
  await render(content);
  expect(host.textContent).toContain("3 steps added");
  expect(instance.userAnswers.steps).toEqual(answer);
  await act(async () => instance.resetAnswers());
  expect(host.textContent).toContain("0 steps added");
});

test("only concurrent figure reads share work and removing the final reader aborts it", async () => {
  const fetch = vi.fn(() => new Promise(() => {}));
  vi.stubGlobal("fetch", fetch);
  await render(<Public />);
  const figures = (count: number) => (
    <>
      <Public />
      <QuestionHTMLToReact html={'<pl-figure src="a.png"/>'.repeat(count)} />
    </>
  );
  await render(figures(2));
  const requests = fetch.mock.calls as unknown as [
    string,
    { signal: globalThis.AbortSignal },
  ][];
  expect(requests.filter(([, opts]) => !opts.signal.aborted)).toHaveLength(1);
  const [url, { signal }] = requests.at(-1)!;
  expect(url).toContain("path=root%2Fa.png");
  await render(null);
  expect(signal.aborted).toBe(true);
});

test("matching preserves prompt punctuation and accepts choices in any row order", async () => {
  await render(
    <QuestionHTMLToReact
      html={
        '<pl-match answers-name="pairs"><pl-item left="A: load" right="10"/><pl-item left="B" right="20"/></pl-match>'
      }
    />,
  );
  const rows = host.querySelectorAll("select");
  for (const index of [1, 0]) {
    await act(async () => {
      rows[index].value = index ? "20" : "10";
      rows[index].dispatchEvent(
        new globalThis.Event("change", { bubbles: true }),
      );
    });
  }
  expect(rows[0].value).toBe("10");
  expect(instance.answerKinds.pairs).toBe("unordered");
  expect(instance.userAnswers.pairs).toEqual(["B:20", "A%3A load:10"]);
});

test("solution panels respect bare and explicit false flags", async () => {
  const panel = (flag: string) => (
    <QuestionHTMLToReact
      html={
        "<pl-solution-panel " +
        flag +
        "><pl-hint>A</pl-hint><pl-hint>Second hint</pl-hint></pl-solution-panel>"
      }
    />
  );
  await render(panel('show-all="false"'));
  expect(host.textContent).not.toContain("Second hint");
  await render(panel("show-all"));
  expect(host.textContent).toContain("Second hint");
});

function Toolbar() {
  const execution = useEditorQuestionController("draft");
  return (
    <QuestionEditorViewControls
      qid="draft"
      adaptive
      execution={execution}
      visiblePanes={["livePreview"]}
    />
  );
}

async function renderToolbar(level: "edit" | "view") {
  await render(
    <QuestionEditorProvider>
      <QuestionAccessContext.Provider value={level}>
        <Toolbar />
      </QuestionAccessContext.Provider>
    </QuestionEditorProvider>,
  );
}

function runtimeButton(label: string) {
  return Array.from(
    host.querySelectorAll<HTMLButtonElement>(
      '[role="group"][aria-label="Execution runtime"] button',
    ),
  ).find((button) => button.textContent?.startsWith(label))!;
}

test("previewing a generator and making it default preserves the variant", async () => {
  const records = [
    {
      language: "javascript",
      enabled: true,
      is_default: true,
      entry: "server.js",
      func_name: "generate",
    },
    {
      language: "python",
      enabled: true,
      is_default: false,
      entry: "custom.py",
      func_name: "build",
    },
  ];
  get.mockResolvedValueOnce({ data: records });
  await renderToolbar("edit");
  expect(runtimeButton("JavaScript").getAttribute("aria-pressed")).toBe("true");
  await act(async () => runtimeButton("Python").click());
  expect(runtimeButton("Python").getAttribute("aria-pressed")).toBe("true");
  expect(runtimeButton("JavaScript").textContent).toContain("Default");
  expect(host.textContent).toContain("custom.py · build()");
  expect(post.mock.lastCall?.[2].params).toEqual({ language: "python" });
  expect(put).not.toHaveBeenCalled();
  const save = Array.from(host.querySelectorAll("button")).find(
    (button) => button.textContent === "Make Python default",
  )!;
  put.mockRejectedValueOnce(new Error("Save unavailable"));
  await act(async () => save.click());
  expect(host.querySelector('[role="alert"]')?.textContent).toContain(
    "Save unavailable",
  );
  expect(runtimeButton("JavaScript").textContent).toContain("Default");
  put.mockResolvedValueOnce({
    data: records.map((row) => ({ ...row, is_default: !row.is_default })),
  });
  await act(async () => save.click());
  expect(put).toHaveBeenLastCalledWith(
    "/questions/draft/runtimes/python/default",
    undefined,
    { headers: { Authorization: "Bearer token" } },
  );
  expect(runtimeButton("Python").textContent).toContain("Default");
  expect(host.textContent).not.toContain("Make Python default");
  expect(host.querySelector('[role="alert"]')).toBeNull();
  expect(post).toHaveBeenCalledTimes(2);
  expect(get).toHaveBeenCalledTimes(1);
});

test("viewers can preview another language without edit controls", async () => {
  await renderToolbar("view");
  await act(async () => runtimeButton("JavaScript").click());
  expect(runtimeButton("JavaScript").getAttribute("aria-pressed")).toBe("true");
  expect(host.textContent).not.toContain("Make JavaScript default");
  expect(host.querySelector('[aria-label="Runtime settings"]')).toBeNull();
  expect(put).not.toHaveBeenCalled();
});

test("configuration and reset target a single encoded question and language", async () => {
  const settings = {
    entry: "custom.py",
    func_name: "build",
    enabled: true,
    is_default: false,
  };
  put.mockResolvedValueOnce({ data: runtimes });
  const headers = { Authorization: "Bearer token" };
  await QuestionRuntimeApi.configureRuntime("token", "a/b", "python", settings);
  expect(put).toHaveBeenCalledWith(
    "/questions/a%2Fb/runtimes/python",
    settings,
    { headers },
  );
  await QuestionRuntimeApi.resetRuntime("token", "a/b", "python");
  expect(post).toHaveBeenCalledWith(
    "/questions/a%2Fb/runtimes/python/reset",
    undefined,
    { headers },
  );
});

async function openSettings(records: unknown[]) {
  get.mockImplementation(async (url: string) => ({
    data: url.endsWith("/filedata")
      ? ["custom.py", "server.py", "server.js"].map((filename) => ({
          filename,
          content: "",
        }))
      : records,
  }));
  await renderToolbar("edit");
  await act(async () =>
    host
      .querySelector<HTMLButtonElement>('[aria-label="Runtime settings"]')!
      .click(),
  );
  expect(get).toHaveBeenCalledWith(
    "/questions/draft/runtimes/",
    expect.objectContaining({ params: { include_disabled: true } }),
  );
  return globalThis.document.querySelector<HTMLElement>('[role="dialog"]')!;
}

function clickInDialog(dialog: HTMLElement, text: string) {
  const button = Array.from(dialog.querySelectorAll("button")).find(
    (b) => b.textContent === text,
  )!;
  return act(async () => button.click());
}

async function selectOption(select: HTMLSelectElement, value: string) {
  await act(async () => {
    select.value = value;
    select.dispatchEvent(new globalThis.Event("change", { bubbles: true }));
  });
}

test("settings change the default without relabelling the current variant", async () => {
  const records = [
    {
      language: "python",
      enabled: true,
      is_default: true,
      entry: "server.py",
      func_name: "generate",
      source: "inferred",
    },
    {
      language: "javascript",
      enabled: true,
      is_default: false,
      entry: "server.js",
      func_name: "generate",
      source: "inferred",
    },
  ];
  const dialog = await openSettings(records);
  await selectOption(dialog.querySelector("select")!, "javascript");
  put.mockResolvedValueOnce({
    data: records.map((row) => ({ ...row, is_default: !row.is_default })),
  });
  await clickInDialog(dialog, "Apply");
  expect(put.mock.lastCall?.[0]).toBe(
    "/questions/draft/runtimes/javascript/default",
  );
  expect(runtimeButton("Python").getAttribute("aria-pressed")).toBe("true");
  expect(runtimeButton("JavaScript").textContent).toContain("Default");
  expect(post).toHaveBeenCalledTimes(1);
});

test("create a custom generator from an empty configuration and retain failed edits", async () => {
  const dialog = await openSettings([]);
  await clickInDialog(dialog, "Python");
  const entry = dialog.querySelectorAll("select")[1];
  expect(Array.from(entry.options).map((o) => o.value)).toEqual([
    "",
    "custom.py",
    "server.py",
  ]);
  await selectOption(entry, "custom.py");
  const confirm = vi.spyOn(globalThis, "confirm").mockReturnValue(false);
  await clickInDialog(dialog, "JavaScript");
  expect(confirm).toHaveBeenCalled();
  put.mockRejectedValueOnce(new Error("Invalid generator"));
  await clickInDialog(dialog, "Save Python settings");
  expect(dialog.textContent).toContain("Invalid generator");
  expect(entry.value).toBe("custom.py");
  expect(put).toHaveBeenCalledWith(
    "/questions/draft/runtimes/python",
    {
      entry: "custom.py",
      func_name: "generate",
      enabled: true,
      is_default: false,
    },
    expect.anything(),
  );
  put.mockResolvedValueOnce({
    data: [
      {
        language: "python",
        enabled: true,
        is_default: true,
        entry: "custom.py",
        func_name: "generate",
        source: "manual",
      },
    ],
  });
  await clickInDialog(dialog, "Save Python settings");
  expect(dialog.textContent).toContain("Custom configuration");
  expect(post).toHaveBeenCalledTimes(2);
});

test("disabled manual definitions can be reset to automatic discovery", async () => {
  const dialog = await openSettings([
    {
      language: "javascript",
      enabled: false,
      is_default: false,
      entry: "server.js",
      func_name: "build",
      source: "manual",
    },
  ]);
  expect(
    dialog.querySelector<HTMLInputElement>('input[type="checkbox"]')?.checked,
  ).toBe(false);
  vi.spyOn(globalThis, "confirm").mockReturnValue(true);
  post.mockResolvedValueOnce({
    data: [
      {
        language: "javascript",
        enabled: true,
        is_default: true,
        entry: "server.js",
        func_name: "generate",
        source: "inferred",
      },
    ],
  });
  await clickInDialog(dialog, "Restore automatic settings");
  expect(post.mock.calls[1][0]).toBe(
    "/questions/draft/runtimes/javascript/reset",
  );
  expect(dialog.textContent).toContain("Automatically detected");
});

test("disabling the default submits one language without a default flag", async () => {
  const python = {
    language: "python",
    enabled: true,
    is_default: true,
    entry: "server.py",
    func_name: "generate",
    source: "inferred",
  };
  const dialog = await openSettings([python]);
  await act(async () =>
    dialog.querySelector<HTMLInputElement>('input[type="checkbox"]')!.click(),
  );
  expect(dialog.querySelector("select")!.disabled).toBe(true);
  put.mockResolvedValueOnce({
    data: [{ ...python, enabled: false, is_default: false, source: "manual" }],
  });
  await clickInDialog(dialog, "Save Python settings");
  expect(put).toHaveBeenCalledExactlyOnceWith(
    "/questions/draft/runtimes/python",
    {
      entry: "server.py",
      func_name: "generate",
      enabled: false,
      is_default: false,
    },
    expect.anything(),
  );
  expect(dialog.textContent).toContain("No enabled runtimes");
});
