// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import {
  MemoryRouter,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { COLLECTION_VIEW_OPTIONS } from "../src/features/collections/library/constants";
import { QUESTION_LIBRARY_TABLE_OPTIONS } from "../src/features/questions/library/constants";
import { LibraryFooter } from "../src/features/questions/library/layout/LibraryFooter";
import { LibraryViews } from "../src/features/workspace/components/LibraryViews";
import { useLibraryView } from "../src/features/workspace/useLibraryView";
import { WorkspaceLayout } from "../src/features/workspace/WorkspaceLayout";
import { TableBaseProvider } from "../src/shared/table";

let host: HTMLDivElement;
let root: Root;
beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
});
afterEach(() => {
  act(() => root.unmount());
  host.remove();
  localStorage.clear();
  vi.unstubAllGlobals();
});

function button(label: string) {
  return [...host.querySelectorAll("button")].find(
    (b) => b.textContent === label,
  )!;
}

test.each([
  ["", "Questions"],
  ["/questions", "Questions"],
  ["/collections", "Collections"],
  ["/questions/new", "Questions"],
  ["/questions/beam/edit", "Questions"],
  ["/collections/statics", "Collections"],
])(
  "workspace highlights the appropriate section for /question_builder%s",
  async (path, section) => {
    await act(async () =>
      root.render(
        <MemoryRouter initialEntries={["/question_builder" + path]}>
          <main>
            <Routes>
              <Route path="/question_builder/*" element={<WorkspaceLayout />} />
            </Routes>
          </main>
        </MemoryRouter>,
      ),
    );
    const current = host.querySelectorAll(
      'nav[aria-label="Workspace"] a[aria-current="page"]',
    );
    expect(current.length).toBeGreaterThan(0);
    expect([...current].every((link) => link.textContent === section)).toBe(
      true,
    );
    expect(host.querySelectorAll("main")).toHaveLength(1);
    if (["", "/questions", "/collections"].includes(path)) {
      expect(host.querySelector("aside")).toBeNull();
      expect(host.querySelector('a[href$="/new"]')).toBeNull();
    }
    if (path.endsWith("/edit"))
      expect(
        host.querySelector("aside button")?.getAttribute("aria-expanded"),
      ).toBe("false");
  },
);

function Views() {
  const [value, onChange] = useLibraryView(QUESTION_LIBRARY_TABLE_OPTIONS);
  const location = useLocation();
  const navigate = useNavigate();
  return (
    <>
      <LibraryViews
        label="Question views"
        options={QUESTION_LIBRARY_TABLE_OPTIONS}
        value={value}
        onChange={onChange}
      />
      <output>{location.search}</output>
      <button onClick={() => navigate(-1)}>Back</button>
      <button onClick={() => navigate(1)}>Forward</button>
    </>
  );
}

test("desktop and phone share one active view across direct links and history", async () => {
  await act(async () =>
    root.render(
      <MemoryRouter initialEntries={["/?keep=yes&view=bookmarks"]}>
        <Views />
      </MemoryRouter>,
    ),
  );
  const select = host.querySelector("select")!;
  const current = () =>
    [...host.querySelectorAll('button[aria-pressed="true"]')].map(
      (b) => b.textContent,
    );
  expect(current()).toEqual(["Bookmarks"]);
  expect(select.value).toBe("bookmarks");
  await act(async () => button("Shared by me").click());
  expect(select.value).toBe("sharedByMe");
  await act(async () => {
    select.value = "myQuestions";
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });
  expect(host.querySelector("output")?.textContent).toBe("?keep=yes");
  await act(async () => button("Back").click());
  expect(current()).toEqual(["Shared by me"]);
  await act(async () => button("Forward").click());
  expect(current()).toEqual(["My questions"]);
});

test("workspace collection options include both sharing directions", () => {
  expect(COLLECTION_VIEW_OPTIONS.map((o) => o.label)).toEqual([
    "My collections",
    "Shared by me",
    "Shared with me",
  ]);
});

test("custom sizes replace the preset selector and apply only positive integers, resetting the page", async () => {
  await act(async () =>
    root.render(
      <TableBaseProvider initialState={{ rowsPerPage: 7, page: 1 }}>
        <LibraryFooter count={2} hasNextPage={false} />
      </TableBaseProvider>,
    ),
  );
  const select = host.querySelector("select")!;
  expect(select.value).toBe("7");
  expect(host.querySelector('input[type="number"]')).toBeNull();
  expect(host.textContent).toContain("8–9");
  expect(button("Next").disabled).toBe(true);
  await act(async () => {
    select.value = "custom";
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });
  expect(host.querySelector("select")).toBeNull();
  const field = host.querySelector("input")!;
  function setSize(size: string) {
    Object.getOwnPropertyDescriptor(
      HTMLInputElement.prototype,
      "value",
    )!.set!.call(field, size);
    field.dispatchEvent(new Event("input", { bubbles: true }));
  }
  for (const value of ["0", "1.5", "-3"]) {
    await act(async () => setSize(value));
    expect(button("Apply").disabled).toBe(true);
  }
  await act(async () => setSize("3"));
  await act(async () => button("Apply").click());
  expect(host.querySelector("select")?.value).toBe("3");
  expect(host.textContent).toContain("Page 1");
  expect(button("Previous").disabled).toBe(true);
});
