// @vitest-environment jsdom
import { act, type ReactNode, StrictMode } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { useEditorQuestionController } from "../src/features/questions/editor/controllers/useEditorQuestionController";
import { useQuestionEditorContext } from "../src/features/questions/editor/store/context";
import { QuestionEditorProvider } from "../src/features/questions/editor/store/QuestionEditorProvider";
import {
  QuestionInstanceProvider,
  type QuestionInstanceStore,
  useQuestionInstance,
} from "../src/features/questions/engine/instance";
import QuestionHTMLToReact from "../src/features/questions/engine/render/QuestionHtmlToReact";
import QuestionView from "../src/features/questions/engine/view/QuestionView";
import { usePublicQuestionController } from "../src/features/questions/published/controllers/usePublicQuestionController";

const { get, post, getIdToken, useAuth } = vi.hoisted(() => {
  const getIdToken = vi.fn();
  const user = { getIdToken };
  return {
    get: vi.fn(),
    post: vi.fn(),
    getIdToken,
    useAuth: vi.fn(() => ({ user })),
  };
});
vi.mock("../src/shared/api/client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../src/shared/api/client")>()),
  default: { get, post },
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
  const list = Promise.withResolvers<unknown>();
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
  const first = Promise.withResolvers<unknown>();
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
  const token = Promise.withResolvers<string>();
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
