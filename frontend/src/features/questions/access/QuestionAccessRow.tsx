import { ChevronRight } from "lucide-react";
import type { ReactNode } from "react";

import { UserAvatar } from "../../../shared/components/User";
import { ShareLevelPicker } from "../../access/components";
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
    <li data-user-id={person.user_id} className="space-y-2 py-3">
      <div className="flex min-w-0 items-center gap-3">
        <UserAvatar
          user={{ id: person.user_id, first_name: name, email: null }}
          showDetails={false}
        />
        <div className="min-w-0 flex-1">
          <p className="wrap-anywhere text-sm font-semibold">{name}</p>
          {source && (
            <p className="mt-1 wrap-anywhere text-sm text-text-muted">
              {source}
            </p>
          )}
        </div>
        {person.direct === null ? (
          <span className="shrink-0 px-3 text-sm font-medium text-text-muted">
            {accessLabels[person.effective]}
          </span>
        ) : person.direct !== "owner" ? (
          <ShareLevelPicker
            variant="ghost"
            resourceType="question"
            value={person.direct}
            label={`Question role for ${name}`}
            disabled={disabled}
            onChange={(level) => onReview(person, level)}
            onRemove={() => onReview(person, null)}
            removeLabel="Remove permission"
          />
        ) : null}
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
          <dl className="mt-2 space-y-1 text-text-muted">
            {person.direct && (
              <div className="flex justify-between gap-3 text-sm">
                <dt>This question</dt>
                <dd>{accessLabels[person.direct]}</dd>
              </div>
            )}
            {person.paths.map((path) => (
              <div key={path.id} className="flex justify-between gap-3 text-sm">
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
