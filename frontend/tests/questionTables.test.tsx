// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { useSearchCollections } from "../src/features/collections/hooks/useSearchCollections";
import { CollectionGrid } from "../src/features/collections/library/components/CollectionGrid";
import PublishedCollectionPage from "../src/features/collections/published/PublishedCollectionPage";
import { QuestionTablesApi } from "../src/features/questions/tables/api";
import api from "../src/shared/api/client";

const { useAuth } = vi.hoisted(() => ({
  useAuth:
    vi.fn<() => { user: null | { getIdToken: () => Promise<string> } }>(),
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
