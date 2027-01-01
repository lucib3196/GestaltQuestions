// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { useSearchCollections } from "../src/features/collections/hooks/useSearchCollections";
import { CollectionGrid } from "../src/features/collections/library/components/CollectionGrid";
import PublishedCollectionPage from "../src/features/collections/published/PublishedCollectionPage";
import { QuestionBookmarksContext } from "../src/features/questions/bookmarks/questionBookmarksContext";
import { SharedWithMeView } from "../src/features/questions/library/views/SharedWithMeView";
import {
  QuestionTablesApi,
  type SharedQuestionTableRow,
} from "../src/features/questions/tables/api";
import { createSharedByMeQuestionTableColumns } from "../src/features/questions/tables/columnConfig";
import { QuestionSharedThroughCell } from "../src/features/questions/tables/components/cells";
import api from "../src/shared/api/client";

const { useAuth } = vi.hoisted(() => ({
  useAuth:
    vi.fn<
      () => { user: null | { uid?: string; getIdToken: () => Promise<string> } }
    >(),
}));
vi.mock("../src/features/auth", async () => ({
  ...(await import("../src/features/auth/types")),
  useAuth,
}));
vi.mock("../src/config/apiConfig", () => ({
  questionAPIURL: "https://api.example.test",
}));

let host: HTMLDivElement;
let root: Root;
beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  useAuth.mockReturnValue({ user: null });
  host = document.createElement("div");
  root = createRoot(host);
});
afterEach(() => {
  act(() => root.unmount());
  localStorage.clear();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

test("anonymous collection pages request only their published IDs and paginate on the server", async () => {
  const rows = Array.from({ length: 6 }, (_, i) => ({
    question_id: String(i),
    title: "Row " + i,
    status: "published",
    isAdaptive: false,
    topics: [],
    question_type: [],
    available_runtimes: [],
  }));
  const question_ids = rows.map((row) => row.question_id);
  const get = vi.spyOn(api, "get").mockResolvedValue({
    data: {
      id: "c",
      title: "Physics",
      question_ids,
      status: "published",
      customization: null,
    },
  });
  const post = vi
    .spyOn(api, "post")
    .mockResolvedValueOnce({ data: rows })
    .mockResolvedValueOnce({ data: rows.slice(5) });
  await act(async () =>
    root.render(
      <MemoryRouter initialEntries={["/collections/c"]}>
        <Routes>
          <Route
            path="/collections/:collectionId"
            element={<PublishedCollectionPage />}
          />
        </Routes>
      </MemoryRouter>,
    ),
  );
  expect(get).toHaveBeenCalledExactlyOnceWith("/public/collections/c");
  expect(post).toHaveBeenCalledExactlyOnceWith(
    "/public/questions/search",
    expect.objectContaining({ question_ids, offset: 0, limit: 6 }),
  );
  expect(host.textContent).toContain("Row 0");
  expect(host.textContent).not.toContain("Row 5");
  const next = () =>
    [...host.querySelectorAll("button")].find(
      (button) => button.textContent === "Next",
    )!;
  await act(async () => next().click());
  expect(post).toHaveBeenLastCalledWith(
    "/public/questions/search",
    expect.objectContaining({ question_ids, offset: 5, limit: 6 }),
  );
  expect(host.textContent).toContain("Row 5");
  expect(next().disabled).toBe(true);
});

test("an empty public bookmark filter never searches the entire catalog", async () => {
  const post = vi.spyOn(api, "post");
  expect(
    await QuestionTablesApi.searchPublishedQuestions({ question_ids: [] }),
  ).toEqual([]);
  expect(post).not.toHaveBeenCalled();
});

test.each([
  ["shared-with-me", QuestionTablesApi.searchSharedWithMe],
  ["bookmarked", QuestionTablesApi.searchBookmarkedQuestions],
  ["accessible", QuestionTablesApi.searchAccessibleQuestions],
] as const)(
  "%s questions use one authenticated table query",
  async (scope, search) => {
    const post = vi.spyOn(api, "post").mockResolvedValue({ data: [] });
    const params = { offset: 5, limit: 6 };
    await search("token", params);
    expect(post).toHaveBeenCalledExactlyOnceWith(
      `/questions/tables/${scope}/search`,
      params,
      { headers: { Authorization: "Bearer token" } },
    );
  },
);

test("shared collections use resource IDs and filter the loaded details locally", async () => {
  useAuth.mockReturnValue({ user: { getIdToken: async () => "token" } });
  const get = vi
    .spyOn(api, "get")
    .mockResolvedValueOnce({
      data: [{ resource_id: "c", resource_type: "collection" }],
    })
    .mockResolvedValueOnce({ data: { id: "c", title: "Physics" } });
  function Results({ title }: { title: string }) {
    const { collections } = useSearchCollections({ title }, 0, "sharedWithMe");
    return <>{collections.map((row) => row.title)}</>;
  }
  await act(async () => root.render(<Results title="" />));
  expect(host.textContent).toBe("Physics");
  expect(get).toHaveBeenLastCalledWith("/collections/c", expect.anything());
  await act(async () => root.render(<Results title="chemistry" />));
  expect(host.textContent).toBe("");
  expect(get).toHaveBeenCalledTimes(2);
});

test("published items in My collections show the current bookmark state", async () => {
  useAuth.mockReturnValue({ user: { getIdToken: async () => "token" } });
  const collection = {
    id: "c",
    title: "Physics",
    status: "published",
    question_ids: [],
  };
  const get = vi.spyOn(api, "get").mockResolvedValue({ data: [collection] });
  const remove = vi.spyOn(api, "delete").mockResolvedValue({ data: true });
  await act(async () =>
    root.render(
      <MemoryRouter>
        <CollectionGrid activeView="myCollections" refreshKey={0} />
      </MemoryRouter>,
    ),
  );
  const button = host.querySelector<HTMLButtonElement>(
    'button[aria-label="Remove bookmark from Physics"]',
  );
  expect(button?.getAttribute("aria-pressed")).toBe("true");
  await act(async () => button?.click());
  expect(remove).toHaveBeenCalledExactlyOnceWith("/collections/c/bookmark", {
    headers: { Authorization: "Bearer token" },
  });
  expect(button?.getAttribute("aria-pressed")).toBe("false");
  expect(get).toHaveBeenCalledTimes(2);
});

const editorPath = {
  id: "structural",
  title: "Structural Mechanics",
  level: "edit",
} as const;
const viewerPath = { id: "design", title: "Design", level: "view" } as const;
const beam: SharedQuestionTableRow = {
  question_id: "beam",
  title: "Beam Deflection",
  isAdaptive: false,
  ai_generated: false,
  status: "draft",
  topics: [],
  question_type: [],
  available_runtimes: [],
  created_at: null,
  updated_at: null,
  access_levels: ["view"],
  granted_to_emails: ["quinn@example.test"],
  granted_by_email: "river@example.test",
  shared_at: "2026-12-31T12:00:00Z",
  access: {
    direct: "view",
    effective: "edit",
    source: "collection",
    paths: [viewerPath, editorPath],
  },
};

function renderIncoming(toggleBookmark = vi.fn()) {
  root.render(
    <MemoryRouter>
      <QuestionBookmarksContext.Provider
        value={{
          bookmarkedQuestionIds: new Set(),
          loading: false,
          pendingQuestionIds: new Set(),
          toggleBookmark,
        }}
      >
        <Routes>
          <Route path="/" element={<SharedWithMeView />} />
          <Route
            path="/question_builder/questions/beam/edit"
            element={<div>Editor opened</div>}
          />
        </Routes>
      </QuestionBookmarksContext.Provider>
    </MemoryRouter>,
  );
}

test("an older response cannot supply the displayed role", async () => {
  vi.spyOn(api, "post").mockResolvedValue({
    data: [{ access_levels: ["view"] }],
  });
  await expect(QuestionTablesApi.searchSharedWithMe("token")).rejects.toThrow(
    "Couldn’t load your question roles",
  );
});

test("the incoming table shows the winning collection and keeps selection and navigation separate", async () => {
  useAuth.mockReturnValue({
    user: { uid: "quinn", getIdToken: async () => "token" },
  });
  const post = vi.spyOn(api, "post").mockResolvedValue({ data: [beam] });
  await act(async () => renderIncoming());
  expect(host.textContent).toContain("Your role");
  expect(host.textContent).toContain("Shared through");
  const cells = host.querySelectorAll("tbody td");
  expect(cells[cells.length - 2].textContent).toBe("Editor");
  const summary = host.querySelector("summary")!;
  expect(summary.textContent).toBe("Structural Mechanics");
  expect(summary.getAttribute("aria-label")).toContain("Beam Deflection");
  const checkbox = host.querySelector<HTMLInputElement>(
    "tbody input[type=checkbox]",
  )!;
  await act(async () => checkbox.click());
  await act(async () => summary.click());
  expect(host.querySelector("details")?.open).toBe(true);
  expect(
    [...host.querySelectorAll("dl > div")].map((row) => row.textContent),
  ).toEqual([
    "This questionViewer",
    "DesignViewer",
    "Structural MechanicsEditor",
  ]);
  expect(checkbox.checked).toBe(true);
  expect(host.textContent).not.toContain("Editor opened");
  expect(post).toHaveBeenCalledTimes(1);
  await act(async () =>
    host.querySelector<HTMLButtonElement>("tbody button")!.click(),
  );
  expect(host.textContent).toBe("Editor opened");
});

test("only collections providing the displayed role count, and the question wins a tie", async () => {
  const paths = [
    viewerPath,
    editorPath,
    { ...editorPath, id: "statics", title: "Statics" },
  ];
  const row = { ...beam, access: { ...beam.access, direct: null, paths } };
  await act(async () => root.render(<QuestionSharedThroughCell row={row} />));
  expect(host.querySelector("summary")?.textContent).toBe("2 collections");
  expect(host.querySelector("summary")?.getAttribute("aria-label")).toBe(
    "2 collections give you Editor access to Beam Deflection",
  );
  expect(host.querySelectorAll("dt")).toHaveLength(3);
  expect(host.textContent).not.toContain("This question");
  await act(async () =>
    root.render(
      <QuestionSharedThroughCell
        row={{
          ...row,
          access: { ...row.access, direct: "edit", source: "direct" },
        }}
      />,
    ),
  );
  expect(host.querySelector("summary")?.textContent).toBe("This question");
  expect(host.querySelectorAll("dt")).toHaveLength(4);
});

test("saved visibility, collection-only metadata, paging and account changes", async () => {
  localStorage.setItem(
    "shared-with-me-question-table-settings",
    JSON.stringify({
      version: 0,
      state: {
        columnVisibility: {
          access_levels: false,
          granted_by_email: true,
          granted_to_emails: true,
          shared_at: true,
        },
      },
    }),
  );
  const inherited = {
    ...beam,
    access_levels: [],
    granted_by_email: null,
    granted_to_emails: [],
    shared_at: null,
    access: { ...beam.access, direct: null, paths: [editorPath] },
  };
  useAuth.mockReturnValue({
    user: { uid: "quinn", getIdToken: async () => "first" },
  });
  const post = vi
    .spyOn(api, "post")
    .mockResolvedValueOnce({
      data: Array.from({ length: 6 }, (_, i) => ({
        ...inherited,
        question_id: String(i),
      })),
    })
    .mockResolvedValueOnce({ data: [inherited] })
    .mockImplementationOnce(() => new Promise(() => {}));
  await act(async () => renderIncoming());
  expect(host.textContent).not.toContain("Your role");
  expect(host.textContent).toContain("Shared through");
  expect(host.querySelector("summary")).toBeNull();
  expect(
    [...host.querySelectorAll("tbody tr:first-child td")]
      .slice(-4)
      .map((cell) => cell.textContent),
  ).toEqual(["Structural Mechanics", "-", "-", "-"]);
  const next = [...host.querySelectorAll("button")].find(
    (button) => button.textContent === "Next",
  )!;
  await act(async () => next.click());
  expect(post).toHaveBeenCalledTimes(2);
  expect(post).toHaveBeenLastCalledWith(
    "/questions/tables/shared-with-me/search",
    expect.objectContaining({ offset: 5, limit: 6 }),
    { headers: { Authorization: "Bearer first" } },
  );
  expect(host.textContent).toContain("Structural Mechanics");
  useAuth.mockReturnValue({
    user: { uid: "river", getIdToken: async () => "second" },
  });
  await act(async () => renderIncoming());
  expect(host.textContent).not.toContain("Structural Mechanics");
  expect(host.textContent).not.toContain("Beam Deflection");
  expect(post).toHaveBeenLastCalledWith(
    "/questions/tables/shared-with-me/search",
    expect.objectContaining({ offset: 0 }),
    { headers: { Authorization: "Bearer second" } },
  );
});

test("outgoing columns describe individually assigned roles", () => {
  expect(
    createSharedByMeQuestionTableColumns()
      .slice(-4)
      .map((column) => column.label),
  ).toEqual(["Assigned roles", "Shared with", "Shared by", "Shared on"]);
});

test.each([
  ["sharedByMe", "shared-by-me"],
  ["sharedWithMe", "shared-with-me"],
] as const)(
  "workspace %s loads each collection once and only labels incoming roles",
  async (view, direction) => {
    useAuth.mockReturnValue({ user: { getIdToken: async () => "token" } });
    const grant = {
      resource_id: "statics",
      resource_type: "collection",
      access_level: "edit",
    };
    const get = vi
      .spyOn(api, "get")
      .mockResolvedValueOnce({
        data:
          view === "sharedByMe"
            ? [grant, { ...grant, access_level: "view" }]
            : [grant],
      })
      .mockResolvedValueOnce({
        data: {
          id: "statics",
          title: "Statics",
          status: "draft",
          question_ids: [],
          description: null,
        },
      });
    await act(async () =>
      root.render(
        <MemoryRouter>
          <Routes>
            <Route
              path="/"
              element={
                <CollectionGrid
                  activeView={view}
                  refreshKey={0}
                  workspace={{ title: "", limit: 4, update: vi.fn() }}
                />
              }
            />
            <Route
              path="/question_builder/collections/statics"
              element={<div>Opened Statics</div>}
            />
          </Routes>
        </MemoryRouter>,
      ),
    );
    expect(get).toHaveBeenNthCalledWith(
      1,
      `/resource-access/${direction}`,
      expect.objectContaining({ params: { resource_type: "collection" } }),
    );
    expect(get).toHaveBeenCalledTimes(2);
    expect(host.querySelectorAll("article")).toHaveLength(1);
    const card = host.querySelector("article")!;
    expect(card.textContent).toContain("0 questions");
    expect(card.textContent?.match(/Draft/g)).toHaveLength(1);
    expect(card.textContent?.includes("Editor")).toBe(view === "sharedWithMe");
    expect(card.textContent).not.toContain("Viewer");
    await act(async () => card.querySelector("button")!.click());
    expect(host.textContent).toBe("Opened Statics");
  },
);

test("compact sharing, selection, bookmark and navigation remain independent across resize", async () => {
  const listeners = new Set<() => void>();
  let matches = true;
  vi.stubGlobal("matchMedia", () => ({
    matches,
    addEventListener: (_: string, listener: () => void) =>
      listeners.add(listener),
    removeEventListener: (_: string, listener: () => void) =>
      listeners.delete(listener),
  }));
  useAuth.mockReturnValue({
    user: { uid: "reader", getIdToken: async () => "token" },
  });
  const post = vi.spyOn(api, "post").mockResolvedValue({ data: [beam] });
  const toggle = vi.fn().mockResolvedValue(undefined);
  await act(async () => renderIncoming(toggle));
  const key = "shared-with-me-question-table-settings";
  const before = localStorage.getItem(key);
  const click = async (selector: string) =>
    act(async () => host.querySelector<HTMLElement>(selector)!.click());
  await click("li input");
  await click("li summary");
  expect(host.querySelector("li details")?.open).toBe(true);
  await click('li button[aria-label="Bookmark Beam Deflection"]');
  expect(toggle).toHaveBeenCalledExactlyOnceWith("beam");
  expect(host.textContent).toContain("1 selected");
  expect(host.textContent).not.toContain("Manage access");
  expect(host.textContent).not.toContain("Editor opened");
  await act(async () => {
    matches = false;
    listeners.forEach((listener) => listener());
  });
  expect(host.querySelector<HTMLInputElement>("tbody input")?.checked).toBe(
    true,
  );
  expect(localStorage.getItem(key)).toBe(before);
  await act(async () => {
    matches = true;
    listeners.forEach((listener) => listener());
  });
  expect(post).toHaveBeenCalledTimes(1);
  await click("li button");
  expect(host.textContent).toBe("Editor opened");
});

test("a delayed incoming request shows loading, then an error with retry and a distinct empty state", async () => {
  useAuth.mockReturnValue({
    user: { uid: "reader", getIdToken: async () => "token" },
  });
  let rejectRequest!: (error: Error) => void;
  vi.spyOn(api, "post")
    .mockImplementationOnce(
      () =>
        new Promise((_, reject) => {
          rejectRequest = reject;
        }),
    )
    .mockResolvedValueOnce({ data: [] });
  await act(async () => renderIncoming());
  expect(host.textContent).toContain("Loading questions");
  expect(host.textContent).not.toContain("No questions");
  await act(async () => rejectRequest(new Error("Offline")));
  expect(host.querySelector('[role="alert"]')?.textContent).toContain(
    "Offline",
  );
  await act(async () =>
    host.querySelector<HTMLButtonElement>('[role="alert"] button')!.click(),
  );
  expect(host.textContent).toContain(
    "No questions have been shared with you yet",
  );
});

test("a hidden column's saved filter can be cleared without losing search or visibility", async () => {
  const key = "shared-with-me-question-table-settings";
  localStorage.setItem(
    key,
    JSON.stringify({
      version: 0,
      state: {
        columnVisibility: { status: false },
        columnFilters: { status: "draft" },
        search: "beam",
        rowsPerPage: 3,
      },
    }),
  );
  useAuth.mockReturnValue({
    user: { uid: "reader", getIdToken: async () => "token" },
  });
  const post = vi.spyOn(api, "post").mockResolvedValue({ data: [beam] });
  await act(async () => renderIncoming());
  expect(host.querySelector("thead")?.textContent).not.toContain("Status");
  expect(host.textContent).toContain("Status · draft");
  const clear = [...host.querySelectorAll("button")].find(
    (button) => button.textContent === "Clear filters",
  )!;
  await act(async () => clear.click());
  expect(post).toHaveBeenLastCalledWith(
    "/questions/tables/shared-with-me/search",
    expect.objectContaining({
      status: null,
      search: "beam",
      offset: 0,
      limit: 4,
    }),
    expect.anything(),
  );
  expect(host.querySelector("thead")?.textContent).not.toContain("Status");
  expect(host.textContent).not.toContain("Clear filters");
});
