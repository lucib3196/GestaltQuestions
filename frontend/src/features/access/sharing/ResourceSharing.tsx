import { useEffect, useMemo, useState } from "react";

import { UserLookupCombobox } from "../../users/components";
import { useUserLookupStore } from "../../users/instance/context";
import { ShareLevelPicker } from "../components";
import type {
  BatchShare,
  GrantRecipientRead,
  ResourceType,
  ShareableAccessLevel,
} from "../types";

type ResourceSharingProps = {
  resourceIds: string[];
  resourceType: ResourceType;
  grants: GrantRecipientRead[];
  disabled: boolean;
  onShare: (payload: BatchShare) => Promise<boolean>;
};

export default function ResourceSharing({
  resourceIds,
  resourceType,
  grants,
  disabled,
  onShare,
}: ResourceSharingProps) {
  const [level, setLevel] = useState<ShareableAccessLevel>("view");
  const selected = useUserLookupStore((s) => s.selectedUsersById);
  const remove = useUserLookupStore((s) => s.removeSelectedUser);
  const clear = useUserLookupStore((s) => s.clearSelectedUsers);
  const excluded = useMemo(
    () => grants.map((grant) => grant.granted_to_id),
    [grants],
  );
  // A conflicting invitation can become a direct grant during the refresh.
  useEffect(() => {
    for (const grant of grants)
      if (Object.hasOwn(selected, grant.user_id)) remove(grant.user_id);
  }, [grants, remove, selected]);

  const ids = Object.values(selected).map((person) => person.id);
  const ready =
    !disabled &&
    ids.length > 0 &&
    resourceIds.length > 0 &&
    !grants.some((grant) => ids.includes(grant.user_id));

  async function invite() {
    if (!ready) return;
    const saved = await onShare({
      resource_ids: resourceIds,
      target_user_ids: ids,
      level,
    });
    if (saved) {
      clear();
      setLevel("view");
    }
  }

  return (
    <fieldset disabled={disabled} className="min-w-0">
      <legend className="mb-2 font-semibold">Add people</legend>
      <div className="grid items-start gap-3 sm:grid-cols-[minmax(0,1fr)_8.5rem_auto]">
        <UserLookupCombobox excluded={excluded} disabled={disabled} />
        <ShareLevelPicker
          label="Role for new people"
          resourceType={resourceType}
          value={level}
          onChange={setLevel}
          disabled={disabled}
        />
        <button
          type="button"
          disabled={!ready}
          onClick={invite}
          className="h-10 rounded-md bg-accent px-5 text-sm font-bold text-bg hover:brightness-110 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:cursor-not-allowed disabled:opacity-65"
        >
          Share
        </button>
      </div>
    </fieldset>
  );
}
