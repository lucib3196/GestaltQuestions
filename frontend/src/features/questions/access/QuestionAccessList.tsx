import { Crown } from "lucide-react";
import type { ReactNode } from "react";

import { UserAvatar } from "../../../shared/components/User";
import type { ShareableAccessLevel } from "../../access/types";
import type { UserRead } from "../../auth";
import type { QuestionAccessRead, QuestionCollaboratorRead } from "../api";
import { QuestionAccessRow } from "./QuestionAccessRow";

type QuestionAccessListProps = {
  owner: UserRead;
  breakdown: QuestionAccessRead;
  disabled: boolean;
  reviewPanel?: ReactNode;
  reviewUserId?: string;
  onReview: (
    person: QuestionCollaboratorRead,
    level: ShareableAccessLevel | null,
  ) => void;
};

export function QuestionAccessList({
  owner,
  breakdown,
  disabled,
  onReview,
  reviewPanel,
  reviewUserId,
}: QuestionAccessListProps) {
  const count = breakdown.people.length + 1;
  const ownerName =
    [owner.first_name, owner.last_name].filter(Boolean).join(" ") ||
    owner.username ||
    owner.email;

  return (
    <section aria-label="People with access">
      <h3 tabIndex={-1} className="flex items-center gap-2 font-semibold">
        People with access
        <span className="text-sm font-medium text-text-muted">
          <span aria-hidden="true">{count}</span>
          <span className="sr-only">
            {count} {count === 1 ? "person" : "people"} shown
          </span>
        </span>
      </h3>
      {breakdown.published && (
        <p className="mt-2 text-sm text-text-muted">
          Anyone can view this published question.
        </p>
      )}
      <ul className="mt-2">
        <li className="flex items-center gap-3 py-3">
          <UserAvatar user={owner} showDetails={false} />
          <span className="min-w-0 flex-1 wrap-anywhere text-sm font-semibold">
            {ownerName ? `${ownerName} (you)` : "You"}
          </span>
          <span className="flex items-center gap-2 px-3 text-sm font-medium text-text-muted">
            <Crown aria-hidden="true" className="size-4" /> Owner
          </span>
        </li>
        {breakdown.people.map((person) => (
          <QuestionAccessRow
            key={person.user_id}
            person={person}
            disabled={disabled}
            onReview={onReview}
            reviewPanel={
              reviewUserId === person.user_id ? reviewPanel : undefined
            }
          />
        ))}
      </ul>
      {breakdown.people.length === 0 && (
        <p className="py-3 text-sm text-text-muted">No other people to show.</p>
      )}
    </section>
  );
}
