import { type ReactNode, useState } from "react";

import { UserLookupCombobox } from "../../users/components";
import { useUserLookupStore } from "../../users/instance/context";
import { UserLookupProvider } from "../../users/instance/UserLookupProvider";
import type { ShareableAccessLevel } from "..";
import { ShareLevelPicker } from "../components";
import { useShareResources } from "../hooks";

type ResourceSharingVariant = "bordered" | "borderless";

type ResourceSharingProps = {
  title: string;
  resourceIds: string[];
  preview?: ReactNode;
  variant?: ResourceSharingVariant;
  onClose?: () => void;
  onShared?: () => void;
};

function ResourceSharingForm({
  title,
  resourceIds,
  preview,
  variant = "bordered",
  onClose,
  onShared,
}: ResourceSharingProps) {
  const { share, loading, error } = useShareResources();
  const [accessLevel, setAccessLevel] = useState<ShareableAccessLevel>("view");
  const selectedUsers = useUserLookupStore((s) => s.selectedUsersById);
  const clearSelectedUsers = useUserLookupStore((s) => s.clearSelectedUsers);
  const userIds = Object.values(selectedUsers).map((user) => user.id);
  const variantClassName =
    variant === "bordered"
      ? "rounded-lg border border-border bg-surface p-5 shadow-soft"
      : "bg-transparent p-0";

  const handleShare = async () => {
    const result = await share({
      resource_ids: resourceIds,
      target_user_ids: userIds,
      level: accessLevel,
    });
    if (result) {
      clearSelectedUsers();
      onShared?.();
      onClose?.();
    }
  };

  return (
    <section className={`w-full text-text ${variantClassName}`}>
      <div className="mb-5 flex items-center justify-between gap-3">
        <h2 className="text-base font-semibold">{title}</h2>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            className="rounded-md border border-border bg-button-secondary px-3 py-1.5 text-sm text-text-muted transition hover:border-border-strong hover:text-text"
          >
            Close
          </button>
        )}
      </div>

      {preview}

      <div className="space-y-5">
        <div className="space-y-2">
          <label className="text-sm font-medium text-text-muted">
            Add people
          </label>
          <UserLookupCombobox maxResults={3} />
        </div>

        <div className="space-y-2">
          <label
            htmlFor="question-share-access-level"
            className="text-sm font-medium text-text-muted"
          >
            Permissions
          </label>

          <ShareLevelPicker
            value={accessLevel}
            onChange={setAccessLevel}
            disabled={loading}
          />
        </div>
      </div>
      {error && <p role="alert">{error}</p>}
      <div className="mt-6 flex justify-end gap-3">
        <button
          type="button"
          onClick={handleShare}
          disabled={loading || !resourceIds.length || !userIds.length}
          className="rounded-md bg-accent px-4 py-2 text-sm font-semibold text-bg transition hover:bg-accent-strong disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? "Sharing..." : "Share"}
        </button>
      </div>
    </section>
  );
}

export default function ResourceSharing({ ...props }: ResourceSharingProps) {
  return (
    <UserLookupProvider>
      <ResourceSharingForm {...props} />
    </UserLookupProvider>
  );
}
