import { Crown } from "lucide-react";

import {
  UserAvatar,
  type UserAvatarPayload,
} from "../../../shared/components/User";
import type { ResourceType, ShareableAccessLevel } from "../types";
import { ShareLevelPicker } from "./ShareLevelPicker";

type AccessDetailRowProps = {
  user: UserAvatarPayload;
} & (
  | { level: "owner" }
  | {
      level: ShareableAccessLevel;
      resourceType: ResourceType;
      disabled: boolean;
      onLevelChange: (level: ShareableAccessLevel) => void;
      onRemove: () => void;
    }
);

export function AccessDetailRow(props: AccessDetailRowProps) {
  const { user, level } = props;
  const name =
    [user.first_name, user.last_name].filter(Boolean).join(" ") ||
    user.username ||
    user.email ||
    "You";
  return (
    <li className="flex items-center gap-2 py-2.5 sm:gap-4 sm:px-2">
      <UserAvatar user={user} showDetails={false} />
      <div className="min-w-0 flex-1">
        <p className="wrap-anywhere text-sm font-semibold">
          {name}
          {level === "owner" && " (you)"}
        </p>
        {user.email && user.email !== name && (
          <p className="w-fit max-w-full wrap-anywhere text-sm text-text-muted">
            {user.email}
          </p>
        )}
      </div>
      {level === "owner" ? (
        <span className="flex items-center gap-2 text-sm font-semibold text-text-muted">
          <Crown className="size-4" aria-hidden="true" />
          Owner
        </span>
      ) : (
        <ShareLevelPicker
          variant="ghost"
          removeLabel="Remove permission"
          label={`Role for ${user.email || name}`}
          resourceType={props.resourceType}
          value={level}
          onChange={props.onLevelChange}
          onRemove={props.onRemove}
          disabled={props.disabled}
        />
      )}
    </li>
  );
}
