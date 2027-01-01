import { isAxiosError } from "axios";
import { Check, FileText, Folder, Globe, Lock } from "lucide-react";

import { AccessBadge } from "../../../access/components";
import { accessLabels } from "../../../access/components/accessLevels";
import { useMyQuestionAccess } from "../../hooks/useQuestionAccessDetails";
import {
  describeQuestionAccess,
  questionRoleActions,
} from "./questionAccessPresentation";

type QuestionAccessPanelProps = {
  questionId: string;
};

export function QuestionAccessPanel({ questionId }: QuestionAccessPanelProps) {
  const { access, loading, error, refresh } = useMyQuestionAccess(questionId);

  if (loading) {
    return (
      <p role="status" className="p-5 text-sm text-text-muted">
        Loading your permissions…
      </p>
    );
  }

  if (error || !access) {
    const status = isAxiosError(error) ? error.response?.status : undefined;
    const denied = status === 401 || status === 403;
    return (
      <div role="alert" className="space-y-3 p-5 text-sm">
        <p>
          {denied
            ? "Your account cannot view these permissions."
            : "We couldn't load your permissions."}
        </p>
        <button
          type="button"
          onClick={refresh}
          className="font-semibold text-accent underline focus-visible:outline-accent"
        >
          Try again
        </button>
      </div>
    );
  }

  const isOwner = access.source === "owner";
  const sourceCount = access.paths.length + Number(access.direct !== null);

  return (
    <div className="space-y-6 p-4 sm:p-6">
      <section className="space-y-2">
        <div className="flex flex-wrap items-center gap-3">
          <h2 className="font-semibold">Your role</h2>
          <AccessBadge level={access.effective} />
        </div>
        <p className="wrap-anywhere text-sm text-text-muted">
          {describeQuestionAccess(access)}
        </p>
      </section>

      <section className="space-y-3">
        <h3 className="text-sm font-semibold">What you can do</h3>
        <ul className="space-y-2">
          {questionRoleActions[access.effective].map((action) => (
            <li key={action} className="flex items-start gap-2 text-sm">
              <Check
                aria-hidden="true"
                className="mt-0.5 size-4 shrink-0 text-approval"
              />
              {action}
            </li>
          ))}
        </ul>
      </section>

      {!isOwner && sourceCount > 0 && (
        <section className="space-y-3">
          <h3 className="text-sm font-semibold">How you have access</h3>
          <dl className="divide-y divide-border-strong border-y border-border-strong">
            {access.direct && (
              <div className="flex items-center gap-3 py-3">
                <dt className="flex min-w-0 flex-1 items-center gap-3 text-sm">
                  <FileText
                    aria-hidden="true"
                    className="size-4 shrink-0 text-text-muted"
                  />
                  This question
                </dt>
                <dd className="shrink-0 text-sm font-medium">
                  {accessLabels[access.direct]}
                </dd>
              </div>
            )}
            {access.paths.map((path) => (
              <div key={path.id} className="flex items-center gap-3 py-3">
                <dt className="flex min-w-0 flex-1 items-center gap-3 wrap-anywhere text-sm">
                  <Folder
                    aria-hidden="true"
                    className="size-4 shrink-0 text-accent"
                  />
                  {path.title}
                </dt>
                <dd className="shrink-0 text-sm font-medium">
                  {accessLabels[path.level]}
                </dd>
              </div>
            ))}
          </dl>
          {sourceCount > 1 && (
            <p className="text-sm text-text-muted">
              Your highest role determines what you can do.
            </p>
          )}
        </section>
      )}

      {access.published && (
        <p className="flex items-start gap-2 text-sm text-text-muted">
          <Globe aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
          Anyone can view this published question.
        </p>
      )}

      {!isOwner && (
        <p className="flex items-start gap-2 text-sm text-text-muted">
          <Lock aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
          The question owner manages sharing.
        </p>
      )}
    </div>
  );
}
