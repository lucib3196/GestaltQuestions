import type { User } from "firebase/auth";
import { beforeEach, expect, test, vi } from "vitest";

import {
  accessDescriptions,
  accessLabel,
  editableAccessLevels,
} from "../src/features/access/components/accessLevels";
import ResourceAccessApi from "../src/features/access/resourceAccessApi";
import {
  type AccessChange,
  accessFailure,
  questionSharingLabel,
  saveAccessChange,
} from "../src/features/access/sharing/sharing";
import type { BatchShare } from "../src/features/access/types";
import { UserAPI } from "../src/features/auth/api";
import type { UserRead } from "../src/features/auth/types";
import { buildCollectionCapabilities } from "../src/features/collections/detail/access/capabilities";
import QuestionAccessApi from "../src/features/questions/api/questionAccessApi";
import { buildQuestionCapabilities } from "../src/features/questions/editor/access/capabilities";
import api from "../src/shared/api/client";

vi.mock("../src/config/apiConfig", () => ({
  questionAPIURL: "https://api.example.test",
}));
vi.mock("firebase/auth", () => ({ getIdToken: async () => "token" }));

const user = { uid: "account" } as User;
const account: UserRead = {
  id: "account",
  roles: ["developer"],
  first_name: null,
  last_name: null,
  email: null,
  username: null,
  institution: null,
};
const auth = { headers: { Authorization: "Bearer token" } };

beforeEach(() => vi.restoreAllMocks());

test("a non-author role skips the profile lookup", async () => {
  const get = vi.spyOn(api, "get");
  expect(
    await UserAPI.canAuthor(user, { ...account, roles: ["student"] }),
  ).toBe(false);
  expect(get).not.toHaveBeenCalled();
});

test.each([200, 403, 404])(
  "workspace requires a profile (HTTP %i)",
  async (status) => {
    const get = vi
      .spyOn(api, "get")
      .mockResolvedValue({ status, data: { id: "profile" } });
    expect(await UserAPI.canAuthor(user, account)).toBe(status === 200);
    expect(get).toHaveBeenCalledWith(
      "/developer/profile/",
      expect.objectContaining(auth),
    );
    const validate = get.mock.calls[0][1]?.validateStatus;
    expect(validate?.(status)).toBe(true);
    expect(validate?.(500)).toBe(false);
  },
);

test("a grant must match both the requested resource and its type", async () => {
  const data = {
    resource_id: "q",
    resource_type: "question",
    source: "direct",
    access_level: "edit",
  };
  vi.spyOn(api, "get").mockResolvedValue({ data });
  await expect(
    ResourceAccessApi.retrieve("token", "q", "question"),
  ).resolves.toEqual(data);
  await expect(
    ResourceAccessApi.retrieve("token", "q", "collection"),
  ).rejects.toThrow();
  await expect(
    ResourceAccessApi.retrieve("token", "other", "question"),
  ).rejects.toThrow();
});

test("loads the question access breakdown", async () => {
  const data = {
    owner_user_id: "owner",
    published: false,
    direct_count: 0,
    people: [],
  };

  const get = vi.spyOn(api, "get").mockResolvedValue({ data });

  const result = await QuestionAccessApi.getBreakdown("token", "question");

  expect(get).toHaveBeenCalledExactlyOnceWith(
    "/questions/question/access/breakdown",
    auth,
  );

  expect(result).toEqual(data);
});

test("loads the current developer's access", async () => {
  const data = {
    direct: "view",
    effective: "edit",
    source: "collection",
    published: false,
    paths: [
      {
        id: "collection",
        title: "Structural Mechanics",
        level: "edit",
      },
    ],
  };

  const get = vi.spyOn(api, "get").mockResolvedValue({ data });

  const result = await QuestionAccessApi.getMyAccess("token", "question");

  expect(get).toHaveBeenCalledExactlyOnceWith(
    "/questions/question/access/me",
    auth,
  );

  expect(result).toEqual(data);
});

test.each(["view", "edit", "full", null] as const)(
  "previews proposed permission %s",
  async (level) => {
    const post = vi.spyOn(api, "post").mockResolvedValue({
      data: { proposed_direct: level },
    });

    const payload = {
      target_user_id: "account",
      proposed_direct: level,
    };

    await QuestionAccessApi.previewChange("token", "question", payload);

    expect(post).toHaveBeenCalledExactlyOnceWith(
      "/questions/question/access/share-preview",
      payload,
      { ...auth, signal: undefined },
    );
  },
);

test.each([401, 403, 404, 500])(
  "preserves question access HTTP %i errors",
  async (status) => {
    const error = { response: { status } };

    vi.spyOn(api, "get").mockRejectedValue(error);

    await expect(
      QuestionAccessApi.getMyAccess("token", "question"),
    ).rejects.toBe(error);
  },
);

test("passes the preview cancellation signal", async () => {
  const controller = new AbortController();

  const post = vi.spyOn(api, "post").mockResolvedValue({
    data: {},
  });

  const payload = {
    target_user_id: "account",
    proposed_direct: null,
  };

  await QuestionAccessApi.previewChange(
    "token",
    "question",
    payload,
    controller.signal,
  );

  expect(post).toHaveBeenCalledExactlyOnceWith(
    "/questions/question/access/share-preview",
    payload,
    { ...auth, signal: controller.signal },
  );
});

test("sharing sends account IDs and returns the backend grant array", async () => {
  const grants = [
    { resource_id: "q", granted_to_id: "profile", access_level: "edit" },
  ];
  const post = vi.spyOn(api, "post").mockResolvedValue({ data: grants });
  const payload = {
    resource_ids: ["q"],
    target_user_ids: ["account"],
    level: "edit",
  } as const;
  const result = await ResourceAccessApi.shareBatch("token", {
    resource_ids: ["q"],
    target_user_ids: ["account"],
    level: "edit",
  });
  expect(post).toHaveBeenCalledExactlyOnceWith(
    "/resource-access/shares/batch",
    payload,
    auth,
  );
  expect(result).toEqual(grants);
});

test("full access has different limits for questions and collections", () => {
  expect(buildQuestionCapabilities("full")).toMatchObject({
    canDelete: true,
    canManageAccess: false,
  });
  expect(buildCollectionCapabilities("full")).toMatchObject({
    canDelete: false,
    canUpdate: true,
    canManageAccess: false,
  });
  expect(buildCollectionCapabilities("edit")).toMatchObject({
    canAddQuestions: true,
    canUpdate: false,
  });
  expect(buildQuestionCapabilities("view").canEdit).toBe(false);
  expect(buildQuestionCapabilities("owner").canManageAccess).toBe(true);
  expect(buildCollectionCapabilities("owner").canManageAccess).toBe(true);
});

test("only owners manage sharing on either resource", () => {
  for (const level of ["view", "edit", "full", "owner"] as const) {
    expect(buildQuestionCapabilities(level).canManageAccess).toBe(
      level === "owner",
    );
    expect(buildCollectionCapabilities(level).canManageAccess).toBe(
      level === "owner",
    );
  }
  expect(editableAccessLevels).toEqual(["view", "edit", "full"]);
  expect(editableAccessLevels.map(accessLabel)).toEqual([
    "Viewer",
    "Editor",
    "Full access",
  ]);
  expect(accessDescriptions.question.full).toContain(
    "delete the original question",
  );
  expect(accessDescriptions.collection.full).toContain(
    "create child collections",
  );
  expect(accessDescriptions.collection.full).not.toContain("delete");
});

test.each([
  [0, "Manage access"],
  [1, "Manage access"],
  [7, "Share 7 questions"],
] as const)(
  "the sharing action reflects %i selected questions",
  (count, label) => {
    expect(questionSharingLabel(count)).toBe(label);
  },
);

test("role and removal requests address the recipient account and only the grant", async () => {
  const patch = vi.spyOn(api, "patch").mockResolvedValue({ data: {} });
  const remove = vi.spyOn(api, "delete").mockResolvedValue({ status: 204 });
  const grant = { resourceId: "q", userId: "account" };
  expect(
    await saveAccessChange("token", {
      ...grant,
      kind: "update",
      level: "full",
    }),
  ).toBe("Role updated.");
  expect(patch).toHaveBeenCalledExactlyOnceWith(
    "/resource-access/q/shares/account",
    { level: "full" },
    auth,
  );
  expect(remove).not.toHaveBeenCalled();
  expect(await saveAccessChange("token", { ...grant, kind: "remove" })).toBe(
    "Permission removed.",
  );
  expect(remove).toHaveBeenCalledExactlyOnceWith(
    "/resource-access/q/shares/account",
    auth,
  );
});

test("a conflicting share is one rejected transaction with distinct recovery instructions", async () => {
  const conflict = {
    isAxiosError: true,
    response: {
      status: 400,
      data: {
        detail: "Invalid resource access request: Access already exists",
      },
    },
  };
  const post = vi.spyOn(api, "post").mockRejectedValue(conflict);
  const patch = vi.spyOn(api, "patch");
  const payload: BatchShare = {
    resource_ids: ["q", "q2"],
    target_user_ids: ["account", "another"],
    level: "view",
  };
  const invite: AccessChange = { kind: "invite", payload };
  await expect(saveAccessChange("token", invite)).rejects.toBe(conflict);
  expect(post).toHaveBeenCalledExactlyOnceWith(
    "/resource-access/shares/batch",
    payload,
    auth,
  );
  expect(patch).not.toHaveBeenCalled();
  expect(accessFailure(conflict, invite).message).toBe(
    "No changes saved. Someone already has a role on one of the selected questions. Adjust the people or questions and try again.",
  );
  expect(
    accessFailure(conflict, {
      kind: "invite",
      payload: { ...invite.payload, resource_ids: ["q"] },
    }).message,
  ).toContain("Someone already has a role in this collection.");
  expect(
    accessFailure({ isAxiosError: true, response: { status: 500 } }).message,
  ).toBe("Couldn't load people with access. Try again.");
  expect(
    accessFailure({ isAxiosError: true, response: { status: 400 } }, invite)
      .reason,
  ).toBe("request");
  expect(
    accessFailure({ isAxiosError: true, response: { status: 403 } }, invite)
      .reason,
  ).toBe("permission");
  expect(accessFailure(new Error("offline"), invite).reason).toBe("network");
});
