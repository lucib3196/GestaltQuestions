import type { UserRead } from "../../auth";
import { AccessDetailRow } from "../components";
import type {
  GrantRecipientRead,
  ResourceType,
  ShareableAccessLevel,
} from "../types";

type AccessDetailListProps = {
  owner: UserRead;
  resourceType: ResourceType;
  access: GrantRecipientRead[];
  disabled: boolean;
  onUpdate: (
    recipient: GrantRecipientRead,
    level: ShareableAccessLevel,
  ) => void;
  onRemove: (recipient: GrantRecipientRead) => void;
};

export default function AccessDetailList({
  owner,
  resourceType,
  access,
  disabled,
  onUpdate,
  onRemove,
}: AccessDetailListProps) {
  return (
    <section aria-label="Direct access">
      <h3 className="mb-1 flex items-center gap-2 font-semibold">
        Direct access{" "}
        <span className="rounded-full border border-border-strong bg-surface-secondary px-2.5 py-0.5 text-xs">
          {access.length + 1}
        </span>
      </h3>
      <ul className="divide-y divide-border-strong">
        <AccessDetailRow user={owner} level="owner" />
        {access.map(
          (grant) =>
            grant.access_level !== "owner" && (
              <AccessDetailRow
                key={grant.user_id}
                user={{ ...grant, id: grant.user_id }}
                level={grant.access_level}
                resourceType={resourceType}
                disabled={disabled}
                onLevelChange={(level) => onUpdate(grant, level)}
                onRemove={() => onRemove(grant)}
              />
            ),
        )}
      </ul>
    </section>
  );
}
