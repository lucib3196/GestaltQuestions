import { Info } from "lucide-react";
import type { ReactNode } from "react";

import { UserAvatar } from "../../../shared/components/User";
import { AccessBadge } from "../../access/components";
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
        <span className="rounded-full border border-border-strong bg-surface-secondary px-2.5 py-0.5 text-xs">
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
      <div
        aria-hidden="true"
        className="mt-4 hidden grid-cols-[minmax(0,1fr)_9rem_10rem] gap-3 border-b border-border-strong pb-2 text-xs font-semibold text-text-muted sm:grid"
      >
        <span>Person</span>
        <span>What they can do</span>
        <span>Role granted here</span>
      </div>
      <ul className="divide-y divide-border-strong">
        <li className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 py-4 sm:grid-cols-[minmax(0,1fr)_9rem_10rem]">
          <div className="flex min-w-0 items-center gap-3">
            <UserAvatar user={owner} showDetails={false} />
            <span className="wrap-anywhere text-sm font-semibold">
              {ownerName ? `${ownerName} (you)` : "You"}
            </span>
          </div>
          <div>
            <AccessBadge level="owner" />
          </div>
          <span className="hidden text-text-muted sm:block">—</span>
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
      <p className="mt-3 flex items-start gap-2 border-t border-border-strong pt-4 text-sm text-text-muted">
        <Info aria-hidden="true" className="mt-0.5 size-4 shrink-0" />A
        collection can give someone a higher role than the one you choose here.
      </p>
    </section>
  );
}
