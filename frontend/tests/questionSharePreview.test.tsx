// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { ManageAccessDialog } from "../src/features/access/sharing/ManageAccessDialog";
import { getQuestionShareOutcome } from "../src/features/questions/access/questionShareOutcome";
import type { QuestionSharePreviewRead } from "../src/features/questions/api/questionAccessTypes";
import api from "../src/shared/api/client";
import { deferred } from "./deferred";

const { user } = vi.hoisted(() => ({
  user: { uid: "owner", getIdToken: async () => "token" },
}));
vi.mock("../src/features/auth", () => ({
  useAuth: () => ({ user, userData: { id: user.uid, first_name: "River" } }),
}));
vi.mock("../src/config/apiConfig", () => ({
  questionAPIURL: "https://api.example.test",
}));
vi.mock("../src/features/access/sharing/ResourceSharing", () => ({
  default: ({
    disabled,
    onShare,
  }: {
    disabled: boolean;
    onShare: (data: unknown) => void;
  }) => (
    <button
      disabled={disabled}
      onClick={() =>
        onShare({
          resource_ids: ["q"],
          target_user_ids: ["alex"],
          level: "view",
        })
      }
    >
      Invite
    </button>
  ),
}));

const path = { id: "a", title: "Statics", level: "edit" } as const;
const person = {
  user_id: "quinn",
  name: "Quinn",
  direct: "view",
  effective: "edit",
  source: "collection",
  source_restricted: false,
  paths: [path],
};
const roster = {
  owner_user_id: "owner",
  published: false,
  direct_count: 1,
  people: [person],
};
const preview: QuestionSharePreviewRead = {
  direct: "view",
  proposed_direct: null,
  before: "edit",
  after: "edit",
  before_source: "collection",
  after_source: "collection",
  effective_changed: false,
  published: false,
  outcome: "unchanged",
  source_restricted: false,
  remaining: [path],
};
const update = {
  ...preview,
  proposed_direct: "edit",
  after_source: "direct",
} as const;
const changed = vi.fn();
const close = vi.fn();
let host: globalThis.HTMLDivElement;
let root: Root;
const doc = globalThis.document;
const button = (text: string) =>
  Array.from(doc.querySelectorAll("button")).find((b) =>
    b.textContent?.startsWith(text),
  )!;
async function click(text: string) {
  await act(async () => button(text).click());
}
async function show(id = "q") {
  await act(async () =>
    root.render(
      <ManageAccessDialog
        resourceId={id}
        resourceType="question"
        title="Beam"
        onClose={close}
        onAccessChanged={changed}
      />,
    ),
  );
}
async function choose(label = "Editor") {
  await show();
  await click("Viewer");
  await click(label);
}
beforeEach(() => {
  user.uid = "owner";
  vi.clearAllMocks();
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
  vi.spyOn(api, "get").mockImplementation(async (url) => ({
    data: url.endsWith("/shares")
      ? [{ user_id: "quinn", access_level: "view", granted_to_id: "profile" }]
      : roster,
  }));
  vi.spyOn(api, "post").mockResolvedValue({ data: update });
  vi.spyOn(api, "patch").mockResolvedValue({ data: {} });
  vi.spyOn(api, "delete").mockResolvedValue({});
});
afterEach(async () => {
  await act(async () => root.unmount());
  host.remove();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

test("explains each server outcome and protects restricted titles", () => {
  expect(getQuestionShareOutcome("Quinn", preview)?.summary).toContain(
    "Statics",
  );
  expect(
    getQuestionShareOutcome("Quinn", {
      ...preview,
      source_restricted: true,
      remaining: [{ ...path, level: "view" }],
    })?.summary,
  ).toBe("Quinn can still edit through a private collection.");
  expect(
    getQuestionShareOutcome("Quinn", {
      ...preview,
      direct: "full",
      before: "full",
      before_source: "direct",
      proposed_direct: "view",
      outcome: "reduced",
    })?.summary,
  ).toContain("can still edit through Statics");
  expect(
    getQuestionShareOutcome("Quinn", {
      ...update,
      before: "view",
      outcome: "increased",
    })?.summary,
  ).toContain("able to edit and publish");
  const lost = { ...preview, after: null, after_source: null };
  expect(
    getQuestionShareOutcome("Quinn", { ...lost, outcome: "none" }),
  ).not.toBeNull();
  expect(
    getQuestionShareOutcome("Quinn", {
      ...lost,
      published: true,
      outcome: "public_only",
    })?.summary,
  ).toContain("published question");
  expect(getQuestionShareOutcome("Quinn", lost)).toBeNull();
});

test("only confirms the reviewed role once", async () => {
  await choose();
  expect(api.patch).not.toHaveBeenCalled();
  expect(button("Viewer").disabled).toBe(true);
  expect(button("Invite").disabled).toBe(true);
  expect(doc.body.textContent).toContain(
    "What they can do will stay the same.",
  );
  await act(async () => {
    button("Save change").click();
    button("Save change").click();
  });
  expect(api.patch).toHaveBeenCalledExactlyOnceWith(
    "/resource-access/q/shares/quinn",
    { level: "edit" },
    expect.anything(),
  );
  expect(changed).toHaveBeenCalledExactlyOnceWith(false);
  expect(api.get).toHaveBeenCalledTimes(4);
});

test("previews removal, clears last question grant and retains collection row", async () => {
  vi.mocked(api.post).mockResolvedValue({ data: preview });
  await choose("Remove permission");
  expect(api.post).toHaveBeenCalledWith(
    "/questions/q/access/share-preview",
    { target_user_id: "quinn", proposed_direct: null },
    expect.anything(),
  );
  expect(api.delete).not.toHaveBeenCalled();
  expect(doc.body.textContent).toContain(
    "Quinn can still edit through Statics.",
  );
  vi.mocked(api.get).mockImplementation(async (url) => ({
    data: url.endsWith("/shares")
      ? []
      : { ...roster, direct_count: 0, people: [{ ...person, direct: null }] },
  }));
  await click("Remove permission");
  expect(api.delete).toHaveBeenCalledExactlyOnceWith(
    "/resource-access/q/shares/quinn",
    expect.anything(),
  );
  expect(changed).toHaveBeenCalledExactlyOnceWith(true);
  expect(doc.body.textContent).toContain("Through Statics");
  expect(doc.body.textContent).toContain("Question permission removed.");
});

test("cancel aborts the old request even if it resolves after a new selection", async () => {
  const late = deferred<{ data: QuestionSharePreviewRead }>();
  vi.mocked(api.post)
    .mockImplementationOnce(() => late.promise)
    .mockResolvedValue({ data: preview });
  await choose();
  expect(button("Save change").disabled).toBe(true);
  await click("Cancel");
  expect(vi.mocked(api.post).mock.calls[0][2]?.signal?.aborted).toBe(true);
  expect(doc.activeElement).toBe(button("Viewer"));
  await click("Viewer");
  await click("Remove permission");
  await act(async () => late.resolve({ data: update }));
  expect(button("Save change")).toBeUndefined();
  expect(button("Remove permission").disabled).toBe(false);
  await click("Cancel");
  expect(api.delete).not.toHaveBeenCalled();
});

test("Escape cancels inline review first", async () => {
  await choose();
  await act(async () => {
    globalThis.window.dispatchEvent(
      new globalThis.KeyboardEvent("keydown", {
        key: "Escape",
        bubbles: true,
        cancelable: true,
      }),
    );
  });
  expect(close).not.toHaveBeenCalled();
  expect(button("Save change")).toBeUndefined();
  expect(doc.activeElement).toBe(button("Viewer"));
});

test.each([{ ...update, direct: "full" }, preview])(
  "refreshes a stale preview",
  async (data) => {
    vi.mocked(api.post).mockResolvedValue({ data });
    await choose();
    expect(button("Save change")).toBeUndefined();
    expect(api.get).toHaveBeenCalledTimes(4);
    expect(api.patch).not.toHaveBeenCalled();
  },
);

test.each([401, 403, 404])(
  "dismisses an unavailable preview (%i)",
  async (status) => {
    vi.mocked(api.post).mockRejectedValue({
      isAxiosError: true,
      response: { status },
    });
    await choose();
    expect(button("Save change")).toBeUndefined();
    if (status === 404) expect(api.get).toHaveBeenCalledTimes(4);
    else expect(doc.body.textContent).not.toContain("Quinn");
  },
);

test("retry checks the preview again without writing", async () => {
  vi.mocked(api.post).mockRejectedValueOnce({
    isAxiosError: true,
    response: { status: 422 },
  });
  await choose();
  expect(button("Save change").disabled).toBe(true);
  await click("Retry");
  expect(button("Save change").disabled).toBe(false);
  expect(api.patch).not.toHaveBeenCalled();
});

test("a failed save reloads the saved role before another review", async () => {
  vi.mocked(api.patch).mockRejectedValueOnce(new Error("offline"));
  await choose();
  await click("Save change");
  expect(api.get).toHaveBeenCalledTimes(4);
  expect(button("Viewer").disabled).toBe(false);
  expect(button("Save change")).toBeUndefined();
});

test("reload after a successful save never repeats the mutation", async () => {
  await choose();
  vi.mocked(api.get).mockRejectedValueOnce(new Error("offline"));
  await click("Save change");
  expect(doc.body.textContent).toContain("Role updated.");
  await click("Reload");
  expect(api.patch).toHaveBeenCalledTimes(1);
});

test("invitations bypass review and refresh both reads", async () => {
  await show();
  await click("Invite");
  expect(api.post).toHaveBeenCalledExactlyOnceWith(
    "/resource-access/shares/batch",
    expect.objectContaining({ target_user_ids: ["alex"] }),
    expect.anything(),
  );
  expect(api.get).toHaveBeenCalledTimes(4);
});

test("a new account cannot confirm the previous review", async () => {
  await choose();
  user.uid = "other";
  await show();
  expect(button("Save change")).toBeUndefined();
  expect(doc.body.textContent).not.toContain("Quinn");
});

test("summarizes the Full access upgrade in one transition and a consequence", async () => {
  vi.mocked(api.get).mockImplementation(async (url) => ({
    data: url.endsWith("/shares")
      ? [{ user_id: "quinn", access_level: "edit", granted_to_id: "profile" }]
      : {
          ...roster,
          people: [{ ...person, direct: "edit", source: "direct", paths: [] }],
        },
  }));
  vi.mocked(api.post).mockResolvedValue({
    data: {
      ...update,
      direct: "edit",
      before_source: "direct",
      proposed_direct: "full",
      after: "full",
      outcome: "increased",
      effective_changed: true,
      remaining: [],
    },
  });
  await show();
  await click("Editor");
  await click("Full access");
  const review = doc.querySelector('[aria-label="Review changes"]')!;
  expect(review.querySelector("table")).toBeNull();
  expect(review.textContent?.match(/Full access/g)).toHaveLength(1);
  expect(review.textContent).toContain(
    "They’ll also be able to delete this question.",
  );
  expect(review.textContent).not.toMatch(
    /Role granted here|What Quinn can do|Review changes/,
  );
  expect(api.patch).not.toHaveBeenCalled();
});

test("removal names the person and question once when no role remains", async () => {
  vi.mocked(api.get).mockImplementation(async (url) => ({
    data: url.endsWith("/shares")
      ? [{ user_id: "quinn", access_level: "view", granted_to_id: "profile" }]
      : {
          ...roster,
          people: [
            { ...person, effective: "view", source: "direct", paths: [] },
          ],
        },
  }));
  vi.mocked(api.post).mockResolvedValue({
    data: {
      ...preview,
      before: "view",
      before_source: "direct",
      after: null,
      after_source: null,
      outcome: "none",
      effective_changed: true,
      remaining: [],
    },
  });
  await choose("Remove permission");
  const dialog = doc.querySelector('[role="alertdialog"]')!;
  expect(dialog.textContent).toContain("Quinn will lose access to Beam.");
  expect(dialog.textContent?.match(/Quinn/g)).toHaveLength(1);
  expect(dialog.querySelector("section")?.classList.contains("border")).toBe(
    false,
  );
  expect(api.delete).not.toHaveBeenCalled();
});

test("collection sharing uses the same people and removal labels without a question preview", async () => {
  const grant = {
    user_id: "quinn",
    access_level: "full",
    first_name: "Quinn",
    email: "quinn@example.test",
  };
  vi.mocked(api.get)
    .mockResolvedValueOnce({ data: [grant] })
    .mockResolvedValue({ data: [] });
  await act(async () =>
    root.render(
      <ManageAccessDialog
        resourceId="collection"
        resourceType="collection"
        title="Math101"
        onClose={close}
        onAccessChanged={changed}
      />,
    ),
  );
  const people = doc.querySelector('[aria-label="People with access"]');
  expect(people?.querySelectorAll("li")).toHaveLength(2);
  expect(people?.textContent).toContain(grant.email);
  expect(doc.body.textContent).not.toMatch(/Direct access|Only the owner/);
  expect(button("Full access").classList.contains("border")).toBe(false);
  await click("Full access");
  await click("Remove permission");
  const dialog = doc.querySelector('[role="alertdialog"]');
  expect(dialog?.textContent).toContain("Remove permission?");
  expect(dialog?.textContent).toContain(
    "Remove Quinn’s Full access role on Math101?",
  );
  expect(api.post).not.toHaveBeenCalled();
  expect(api.delete).not.toHaveBeenCalled();
  await click("Remove permission");
  expect(api.delete).toHaveBeenCalledExactlyOnceWith(
    "/resource-access/collection/shares/quinn",
    expect.anything(),
  );
  expect(doc.body.textContent).toContain("Permission removed.");
});
