// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { GrantRecipientRead } from "../src/features/access/types";
import type { UserRead } from "../src/features/auth/types";
import {
  getQuestionAccessSource,
  questionGrantsMatch,
} from "../src/features/questions/access/questionAccess";
import { QuestionAccessList } from "../src/features/questions/access/QuestionAccessList";
import { useQuestionSharing } from "../src/features/questions/access/useQuestionSharing";
import type {
  QuestionAccessRead,
  QuestionCollaboratorRead,
} from "../src/features/questions/api/questionAccessTypes";
import api from "../src/shared/api/client";

const { user } = vi.hoisted(() => ({
  user: { getIdToken: async () => "token" },
}));
vi.mock("../src/features/auth", () => ({ useAuth: () => ({ user }) }));
vi.mock("../src/config/apiConfig", () => ({
  questionAPIURL: "https://api.example.test",
}));

const owner: UserRead = {
  id: "owner",
  first_name: "River",
  last_name: null,
  email: null,
  username: null,
  institution: null,
  roles: ["developer"],
};
const person: QuestionCollaboratorRead = {
  user_id: "quinn",
  name: "Quinn",
  direct: "view",
  effective: "edit",
  source: "collection",
  source_restricted: false,
  paths: [
    { id: "a", title: "Engineering Fundamentals", level: "view" },
    { id: "b", title: "Structural Mechanics", level: "edit" },
  ],
};
const breakdown: QuestionAccessRead = {
  owner_user_id: "owner",
  published: false,
  direct_count: 1,
  people: [person],
};
const grant: GrantRecipientRead = {
  id: "grant",
  resource_id: "question",
  granted_by_id: "owner-profile",
  granted_to_id: "quinn-profile",
  user_id: "quinn",
  access_level: "view",
  first_name: "Quinn",
  last_name: "",
  username: null,
  email: "quinn@example.test",
  created_at: "",
  updated_at: "",
};
const onReview = vi.fn();
let host: globalThis.HTMLDivElement;
let root: Root;

beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  host = globalThis.document.createElement("div");
  globalThis.document.body.appendChild(host);
  root = createRoot(host);
  onReview.mockClear();
});

afterEach(async () => {
  await act(async () => root.unmount());
  host.remove();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

async function show(data = breakdown) {
  await act(async () =>
    root.render(
      <QuestionAccessList
        owner={owner}
        breakdown={data}
        disabled={false}
        onReview={onReview}
      />,
    ),
  );
}

test("uses the collection providing the effective role", () => {
  expect(getQuestionAccessSource(person)).toBe(
    "Can edit through Structural Mechanics",
  );
});

test("respects the server's question source for direct-only and tied roles", () => {
  const direct = { ...person, source: "direct", direct: "edit" } as const;
  expect(getQuestionAccessSource({ ...direct, paths: [] })).toBeNull();
  expect(getQuestionAccessSource(direct)).toBeNull();
});

test("keeps a weaker visible path separate from the private explanation", async () => {
  const restricted = {
    ...person,
    direct: null,
    source_restricted: true,
    paths: person.paths.slice(0, 1),
  };
  await show({ ...breakdown, direct_count: 0, people: [restricted] });
  expect(host.textContent).toContain("Through a private collection");
  expect(host.querySelector("details")?.textContent).toContain(
    "Engineering FundamentalsViewer",
  );
  expect(host.textContent).not.toContain("Structural Mechanics");
});

test("counts the owner once and keeps publication separate", async () => {
  await show({ ...breakdown, published: true, direct_count: 0, people: [] });
  expect(host.querySelectorAll("li")).toHaveLength(1);
  expect(host.textContent).toContain("River (you)");
  expect(host.textContent).toContain("1 person shown");
  expect(host.textContent).toContain("No other people to show.");
  expect(host.textContent).toContain(
    "Anyone can view this published question.",
  );
  expect(host.querySelector("button")).toBeNull();
});

test("collection-only collaborators count as people and have no picker", async () => {
  await show({
    ...breakdown,
    direct_count: 0,
    people: [{ ...person, direct: null, name: " " }],
  });
  expect(host.textContent).toContain("2 people shown");
  expect(host.textContent).toContain("Unnamed collaborator");
  expect(host.textContent).toContain("Through Structural Mechanics");
  expect(host.querySelector("button")).toBeNull();
  expect(host.querySelector("details")?.textContent).not.toContain(
    "This question",
  );
});

test("explains editing alongside the saved Viewer role and discloses every path", async () => {
  await show();
  expect(host.textContent).toContain("Can edit through Structural Mechanics");
  expect(host.querySelector("button")?.getAttribute("aria-label")).toBe(
    "Question role for Quinn: Viewer",
  );
  host.querySelector("summary")!.click();
  expect(host.querySelector("details")?.open).toBe(true);
  expect(
    Array.from(host.querySelectorAll("dl > div"), (row) => row.textContent),
  ).toEqual([
    "This questionViewer",
    "Engineering FundamentalsViewer",
    "Structural MechanicsEditor",
  ]);
});

test.each([
  ["Editor", "edit"],
  ["Remove permission", null],
])(
  "requests review for %s without changing the saved role",
  async (label, level) => {
    vi.stubGlobal(
      "ResizeObserver",
      class {
        observe() {}
        unobserve() {}
        disconnect() {}
      },
    );
    await show();
    const picker = host.querySelector("button")!;
    await act(async () => picker.click());
    const item = Array.from(
      globalThis.document.querySelectorAll("button"),
    ).find((button) => button.textContent?.startsWith(label));
    expect(item).toBeDefined();
    await act(async () => item!.click());
    expect(onReview).toHaveBeenCalledExactlyOnceWith(person, level);
    expect(picker.textContent).toBe("Viewer");
  },
);

test("checks grants by account, role and count", () => {
  expect(questionGrantsMatch(breakdown, [grant])).toBe(true);
  expect(questionGrantsMatch(breakdown, [])).toBe(false);
  expect(questionGrantsMatch(breakdown, [{ ...grant, user_id: "other" }])).toBe(
    false,
  );
  expect(
    questionGrantsMatch(breakdown, [{ ...grant, access_level: "edit" }]),
  ).toBe(false);
});

function SharingState() {
  const state = useQuestionSharing("question");
  return (
    <output>
      {JSON.stringify({
        visible: Boolean(state.breakdown),
        canModify: state.canModify,
        inconsistent: state.inconsistent,
      })}
    </output>
  );
}

test.each([
  [200, true, true, false],
  [401, false, false, false],
  [403, false, false, false],
  [500, true, false, false],
  ["mismatched", true, false, true],
] as const)(
  "handles grants read scenario %s",
  async (status, visible, canModify, inconsistent) => {
    vi.spyOn(api, "get").mockImplementation(async (url) => {
      if (url.endsWith("/breakdown")) return { data: breakdown };
      if (status === 200) return { data: [grant] };
      if (status === "mismatched") return { data: [] };
      throw { isAxiosError: true, response: { status } };
    });
    await act(async () => root.render(<SharingState />));
    expect(JSON.parse(host.textContent!)).toEqual({
      visible,
      canModify,
      inconsistent,
    });
  },
);

test("a question-only role appears once with no redundant source or headers", async () => {
  await show({
    ...breakdown,
    people: [{ ...person, direct: "edit", source: "direct", paths: [] }],
  });
  expect(host.textContent?.match(/Editor/g)).toHaveLength(1);
  expect(host.textContent).not.toMatch(
    /Role granted here|What they can do|This question/,
  );
  expect(host.querySelector("button")?.classList.contains("border")).toBe(
    false,
  );
});
