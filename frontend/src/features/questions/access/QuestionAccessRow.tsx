import { ChevronRight } from "lucide-react";
import type { ReactNode } from "react";

import { UserAvatar } from "../../../shared/components/User";
import { AccessBadge, ShareLevelPicker } from "../../access/components";
import { accessLabels } from "../../access/components/accessLevels";
import type { ShareableAccessLevel } from "../../access/types";
import type { QuestionCollaboratorRead } from "../api";
import { getQuestionAccessSource, hasAccessDetails } from "./questionAccess";

type QuestionAccessRowProps = {
  person: QuestionCollaboratorRead;
  disabled: boolean;
  reviewPanel?: ReactNode;
  onReview: (
    person: QuestionCollaboratorRead,
    level: ShareableAccessLevel | null,
  ) => void;
};

export function QuestionAccessRow({
  person,
  disabled,
  onReview,
  reviewPanel,
}: QuestionAccessRowProps) {
  const name = person.name.trim() || "Unnamed collaborator";
  const source = getQuestionAccessSource(person);

  return (
    <li data-user-id={person.user_id} className="space-y-3 py-4">
      <div className="grid min-w-0 grid-cols-[minmax(0,1fr)_auto] items-start gap-3 sm:grid-cols-[minmax(0,1fr)_9rem_10rem] sm:items-center">
        <div className="flex min-w-0 items-start gap-3">
          <UserAvatar
            user={{ id: person.user_id, first_name: name, email: null }}
            showDetails={false}
          />
          <div className="min-w-0">
            <p className="wrap-anywhere text-sm font-semibold">{name}</p>
            <p className="mt-1 wrap-anywhere text-sm text-text-muted">
              {source}
            </p>
          </div>
        </div>

        <div>
          <AccessBadge level={person.effective} />
        </div>

        <div className="col-span-2 sm:col-span-1">
          {person.direct === null ? (
            <span className="text-sm text-text-muted">Collection only</span>
          ) : person.direct !== "owner" ? (
            <div className="grid gap-1.5">
              <span className="text-xs text-text-muted sm:hidden">
                Role granted here
              </span>
              <ShareLevelPicker
                resourceType="question"
                value={person.direct}
                label={`Role granted here for ${name}`}
                disabled={disabled}
                onChange={(level) => onReview(person, level)}
                onRemove={() => onReview(person, null)}
                removeLabel="Remove question permission"
              />
            </div>
          ) : null}
        </div>
      </div>

      {hasAccessDetails(person) && (
        <details className="group sm:ml-13">
          <summary className="flex cursor-pointer list-none items-center gap-1 text-sm font-medium text-accent focus-visible:outline-2 focus-visible:outline-accent">
            <ChevronRight
              aria-hidden="true"
              className="size-4 group-open:rotate-90"
            />
            How they have access
          </summary>
          <dl className="mt-3 divide-y divide-border rounded-md border border-border bg-surface-secondary px-3">
            {person.direct && (
              <div className="flex justify-between gap-3 py-2 text-sm">
                <dt>This question</dt>
                <dd>{accessLabels[person.direct]}</dd>
              </div>
            )}
            {person.paths.map((path) => (
              <div
                key={path.id}
                className="flex justify-between gap-3 py-2 text-sm"
              >
                <dt className="min-w-0 wrap-anywhere">{path.title}</dt>
                <dd className="shrink-0">{accessLabels[path.level]}</dd>
              </div>
            ))}
          </dl>
        </details>
      )}
      {reviewPanel}
    </li>
  );
}
