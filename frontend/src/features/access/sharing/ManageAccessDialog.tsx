import { Dialog, DialogBackdrop, DialogPanel } from "@headlessui/react";
import { Lock } from "lucide-react";
import { useState } from "react";

import { useAuth } from "../../auth";
import { QuestionSharingDialog } from "../../questions/access/QuestionSharingDialog";
import { UserLookupProvider } from "../../users/instance/UserLookupProvider";
import { AccessHeader } from "../components";
import { useResourceGrants, useShareResources } from "../hooks";
import type { GrantRecipientRead, ResourceType } from "../types";
import AccessDetailList from "./AccessDetailList";
import { ConfirmRemovalDialog } from "./ConfirmRemovalDialog";
import ResourceSharing from "./ResourceSharing";
import { questionSharingLabel } from "./sharing";

type DialogActions = {
  onClose: () => void;
  onAccessChanged?: (removedLastGrant: boolean) => void;
};

type ManageAccessDialogProps = DialogActions & {
  resourceId: string;
  resourceType: ResourceType;
  title: string;
};

export function ManageAccessDialog(props: ManageAccessDialogProps) {
  const { user, userData } = useAuth();
  if (props.resourceType === "question") {
    return (
      <QuestionSharingDialog
        key={`${user?.uid}:${userData?.id}:${props.resourceId}`}
        {...props}
      />
    );
  }
  return <CollectionSharingDialog {...props} />;
}

function CollectionSharingDialog({
  resourceId,
  resourceType,
  title,
  ...actions
}: ManageAccessDialogProps) {
  const grants = useResourceGrants(resourceId);
  return (
    <SharingDialog
      key={resourceId}
      {...actions}
      resourceIds={[resourceId]}
      resource={{ id: resourceId, type: resourceType, title, grants }}
    />
  );
}

export function BulkShareDialog({
  resourceIds,
  ...actions
}: DialogActions & { resourceIds: string[] }) {
  return (
    <SharingDialog
      key={resourceIds.join(",")}
      {...actions}
      resourceIds={resourceIds}
    />
  );
}

const noGrants: GrantRecipientRead[] = [];

type SharingDialogProps = DialogActions & {
  resourceIds: string[];
  resource?: {
    id: string;
    type: ResourceType;
    title: string;
    grants: ReturnType<typeof useResourceGrants>;
  };
};

function SharingDialog({
  resourceIds,
  resource,
  onClose,
  onAccessChanged,
}: SharingDialogProps) {
  const { userData } = useAuth();
  const [removing, setRemoving] = useState<GrantRecipientRead | null>(null);
  const grants = resource?.grants;
  const { save, saving, failure, success } = useShareResources((change) => {
    grants?.refresh();
    onAccessChanged?.(change.kind === "remove" && grants?.access.length === 1);
  });
  const disabled =
    saving ||
    Boolean(grants?.loading || grants?.error) ||
    failure?.reason === "permission" ||
    !userData;
  function close() {
    if (!saving) onClose();
  }

  return (
    <Dialog open onClose={close} className="relative z-50">
      <DialogBackdrop className="fixed inset-0 bg-black/60" />
      <div className="fixed inset-0 flex items-center justify-center p-3 sm:p-5">
        <DialogPanel className="max-h-[90dvh] w-full max-w-3xl space-y-6 overflow-y-auto overscroll-contain rounded-lg border border-text-soft/60 bg-bg p-4 text-text shadow-soft sm:p-7">
          <AccessHeader
            heading={questionSharingLabel(resourceIds.length)}
            resource={resource}
            onClose={close}
            disabled={saving}
          />
          <UserLookupProvider>
            <ResourceSharing
              resourceType={resource?.type ?? "question"}
              resourceIds={resourceIds}
              grants={grants?.access ?? noGrants}
              disabled={disabled}
              onShare={(payload) => save({ kind: "invite", payload })}
            />
          </UserLookupProvider>
          {failure && (
            <p
              role="alert"
              className="rounded-md border border-warning-border bg-warning-muted p-3 text-sm"
            >
              {failure.message}
            </p>
          )}
          {(saving || success) && (
            <p role="status" className="text-sm font-medium text-text">
              {saving ? "Saving changes…" : success}
            </p>
          )}
          {resource &&
            userData &&
            grants &&
            (grants.loading ? (
              <p role="status" className="text-sm text-text-muted">
                Loading people with access…
              </p>
            ) : grants.error ? (
              <div role="alert" className="text-sm">
                {grants.error}{" "}
                <button
                  type="button"
                  className="font-semibold text-accent underline"
                  onClick={grants.refresh}
                >
                  Retry
                </button>
              </div>
            ) : (
              <AccessDetailList
                owner={userData}
                resourceType={resource.type}
                access={grants.access}
                disabled={disabled}
                onUpdate={(grant, level) => {
                  if (!disabled && grant.access_level !== level)
                    void save({
                      kind: "update",
                      resourceId: resource.id,
                      userId: grant.user_id,
                      level,
                    });
                }}
                onRemove={setRemoving}
              />
            ))}
          {!resource && (
            <footer className="flex items-center gap-2 text-sm text-text-muted">
              <Lock className="size-4 shrink-0" aria-hidden="true" />
              Only the owner can manage access.
            </footer>
          )}
          {resource && removing && (
            <ConfirmRemovalDialog
              recipient={removing}
              title={resource.title}
              onCancel={() => setRemoving(null)}
              onConfirm={() => {
                setRemoving(null);
                if (!disabled)
                  void save({
                    kind: "remove",
                    resourceId: resource.id,
                    userId: removing.user_id,
                  });
              }}
            />
          )}
        </DialogPanel>
      </div>
    </Dialog>
  );
}
