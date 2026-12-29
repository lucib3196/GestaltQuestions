import type { User } from "firebase/auth";
import { beforeEach, expect, test, vi } from "vitest";

import ResourceAccessApi from "../src/features/access/resourceAccessApi";
import { UserAPI } from "../src/features/auth/api";
import type { UserRead } from "../src/features/auth/types";
import { buildCollectionCapabilities } from "../src/features/collections/detail/access/capabilities";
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
