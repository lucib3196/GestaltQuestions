// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { MyQuestionAccessRead } from "../src/features/questions/api/questionAccessTypes";
import { QuestionAccessContext } from "../src/features/questions/editor/access/context";
import { QuestionAccessPanel } from "../src/features/questions/editor/settings/QuestionAccessPanel";
import { QuestionSettingsAction } from "../src/features/questions/editor/settings/QuestionSettingsAction";
import api from "../src/shared/api/client";
import { deferred } from "./deferred";

const { user } = vi.hoisted(() => ({
  user: { getIdToken: async () => "token" },
}));
vi.mock("../src/features/auth", () => ({ useAuth: () => ({ user }) }));
vi.mock("../src/config/apiConfig", () => ({
  questionAPIURL: "https://api.example.test",
}));
vi.mock("../src/features/questions/metadata", () => ({
  QuestionMetadataEditorPanel: () => <p>Metadata</p>,
}));

const collection = {
  id: "c",
  title: "Structural Mechanics",
  level: "edit",
} as const;
const mixed: MyQuestionAccessRead = {
  direct: "view",
  effective: "edit",
  source: "collection",
  published: false,
  paths: [{ id: "a", title: "Fundamentals", level: "view" }, collection],
};
const doc = globalThis.document;
let root: Root;
let host: globalThis.HTMLDivElement;
beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
  host = doc.createElement("div");
  doc.body.appendChild(host);
  root = createRoot(host);
  vi.spyOn(api, "get").mockResolvedValue({ data: mixed });
});
afterEach(async () => {
  await act(async () => root.unmount());
  host.remove();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

async function show(id = "q") {
  await act(async () => root.render(<QuestionAccessPanel questionId={id} />));
}
async function click(label: string) {
  const button = Array.from(doc.querySelectorAll("button")).find(
    (b) => b.textContent === label,
  );
  expect(button).toBeDefined();
  await act(async () => button!.click());
}

test("explains the current role and lists each permission in plain language", async () => {
  await show();
  expect(host.textContent).toContain(
    "You can edit this question through the Structural Mechanics collection.",
  );
  expect(host.textContent).toContain(
    "Your highest role determines what you can do.",
  );
  expect(
    Array.from(host.querySelectorAll("dl > div"), (row) => row.textContent),
  ).toEqual([
    "This questionViewer",
    "FundamentalsViewer",
    "Structural MechanicsEditor",
  ]);
  expect(host.textContent).not.toMatch(
    /direct|effective|inherited|grant|restricted/i,
  );
  expect(host.querySelector("button")).toBeNull();
});

test.each([
  ["view", "as a Viewer.", 2],
  ["edit", "as an Editor.", 4],
  ["full", "You have Full access to this question.", 5],
  ["owner", "You own this question and manage sharing.", 6],
] as const)("explains %s capabilities", async (level, summary, count) => {
  const owner = level === "owner";
  vi.mocked(api.get).mockResolvedValue({
    data: {
      ...mixed,
      direct: owner ? null : level,
      effective: level,
      source: owner ? "owner" : "direct",
      paths: [],
    },
  });
  await show();
  expect(host.textContent).toContain(summary);
  expect(host.querySelectorAll("li")).toHaveLength(count);
  expect(host.textContent?.includes("Publish this question")).toBe(
    level !== "view",
  );
  expect(host.textContent?.includes("Delete this question")).toBe(
    owner || level === "full",
  );
  expect(host.textContent?.includes("Manage who has access")).toBe(owner);
  expect(
    host.textContent?.includes("The question owner manages sharing."),
  ).toBe(!owner);
  expect(host.querySelectorAll("dt")).toHaveLength(owner ? 0 : 1);
});

test("omits the empty question row and keeps publication separate", async () => {
  vi.mocked(api.get).mockResolvedValue({
    data: { ...mixed, direct: null, paths: [collection], published: true },
  });
  await show();
  expect(host.querySelectorAll("dt")).toHaveLength(1);
  expect(host.querySelector("dt")?.textContent).toBe(collection.title);
  expect(host.textContent).toContain(
    "Anyone can view this published question.",
  );
  expect(host.textContent).not.toContain("highest role");
});

test("follows the server when roles tie", async () => {
  vi.mocked(api.get).mockResolvedValue({
    data: { ...mixed, direct: "edit", source: "direct" },
  });
  await show();
  expect(host.textContent).toContain(
    "This question was shared with you as an Editor.",
  );
  expect(host.querySelectorAll("dt")).toHaveLength(3);
});

test.each([401, 403])(
  "clears previous permissions while loading and after HTTP %i",
  async (status) => {
    await show();
    const next = deferred<void>();
    vi.mocked(api.get).mockImplementationOnce(async () => {
      await next.promise;
      throw { isAxiosError: true, response: { status } };
    });
    await show("other");
    expect(host.textContent).toBe("Loading your permissions…");
    await act(async () => next.resolve());
    expect(host.textContent).toContain(
      "Your account cannot view these permissions.",
    );
    expect(host.textContent).not.toContain(collection.title);
  },
);

test("offers retry after a network failure", async () => {
  vi.mocked(api.get).mockRejectedValueOnce(new Error("offline"));
  await show();
  expect(host.textContent).toContain("We couldn't load your permissions.");
  await click("Try again");
  expect(host.textContent).toContain(collection.title);
});

test("loads only when Access opens and refreshes on the next visit", async () => {
  await act(async () =>
    root.render(
      <QuestionAccessContext.Provider value="edit">
        <QuestionSettingsAction
          qid="q"
          metadata={null}
          metadataLoading={false}
          onMetadataSaved={vi.fn()}
        />
      </QuestionAccessContext.Provider>,
    ),
  );
  await click("Question settings");
  expect(doc.body.textContent).toContain("Metadata");
  expect(api.get).not.toHaveBeenCalled();
  await click("Access");
  expect(api.get).toHaveBeenCalledExactlyOnceWith("/questions/q/access/me", {
    headers: { Authorization: "Bearer token" },
  });
  expect(doc.body.textContent).toContain(collection.title);
  await click("General");
  expect(doc.body.textContent).not.toContain(collection.title);
  await click("Access");
  expect(api.get).toHaveBeenCalledTimes(2);
});
