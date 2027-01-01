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
    <section aria-label="People with access">
      <h3 className="mb-1 flex items-center gap-2 font-semibold">
        People with access{" "}
        <span className="text-sm font-medium text-text-muted">
          {access.length + 1}
        </span>
      </h3>
      <ul className="mt-2">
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
