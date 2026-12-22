import clsx from "clsx";
import type { ReactNode } from "react";
import { useState } from "react";

import { useAuth } from "../../auth";
import {
  type GrantRecipientRead,
  ResourceAccessApi,
  type ShareableAccessLevel,
} from "..";
import {
  accessDetailContainerStyles,
  AccessDetailRow,
  type AccessDetailVariant,
} from "../components";

type AccessDetailListProps = {
  resourceId: string;
  access: GrantRecipientRead[];
  loading?: boolean;
  error?: string | null;
  variant?: AccessDetailVariant;
  onAccessChanged?: () => unknown;
};

function AccessDetailStatus({
  children,
  warning = false,
}: {
  children: ReactNode;
  warning?: boolean;
}) {
  return (
    <div
      className={clsx("text-sm", warning ? "text-warning" : "text-text-muted")}
    >
      {children}
    </div>
  );
}

export default function AccessDetailList({
  resourceId,
  access,
  loading = false,
  error = null,
  variant = "compact",
  onAccessChanged,
}: AccessDetailListProps) {
  const styles = accessDetailContainerStyles[variant];
  const { user } = useAuth();
  const [saving, setSaving] = useState(false);
  const [mutationError, setMutationError] = useState<string | null>(null);
  const isBusy = loading || saving || !user;

  async function changeAccess(userId: string, level?: ShareableAccessLevel) {
    if (!user || isBusy) return;
    setSaving(true);
    setMutationError(null);
    try {
      const token = await user.getIdToken();
      if (level)
        await ResourceAccessApi.update(token, resourceId, userId, level);
      else await ResourceAccessApi.revoke(token, resourceId, userId);
      onAccessChanged?.();
    } catch (err) {
      setMutationError(
        err instanceof Error ? err.message : "Unable to update access.",
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className={clsx(styles.section, "overflow-visible")}>
      <header
        className={clsx(
          "flex items-center justify-between gap-3",
          styles.header,
        )}
      >
        <div className="min-w-0">
          <h2 className="text-sm font-semibold text-text">Who has access</h2>
          <p className="mt-0.5 text-xs text-text-muted">
            Review collaborators and update their permission level.
          </p>
        </div>
        {!loading && !error ? (
          <span className="shrink-0 rounded-md border border-border bg-surface px-2 py-1 text-xs font-semibold text-text-muted">
            {access.length} {access.length === 1 ? "person" : "people"}
          </span>
        ) : null}
      </header>

      <div className={clsx(styles.body, "overflow-visible")}>
        {mutationError && <p role="alert">{mutationError}</p>}
        {loading ? (
          <AccessDetailStatus>Loading shared access...</AccessDetailStatus>
        ) : null}
        {!loading && error ? (
          <AccessDetailStatus warning>{error}</AccessDetailStatus>
        ) : null}
        {!loading && !error && access.length === 0 ? (
          <AccessDetailStatus>No one else has access yet.</AccessDetailStatus>
        ) : null}
        {!loading && !error
          ? access.map((details) => (
              <AccessDetailRow
                key={details.id}
                details={details}
                disabled={isBusy}
                variant={variant}
                onLevelChange={(level) => changeAccess(details.user_id, level)}
                onRevokeAccess={() => changeAccess(details.user_id)}
              />
            ))
          : null}
      </div>
    </section>
  );
}
