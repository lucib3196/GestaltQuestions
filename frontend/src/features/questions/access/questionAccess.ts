import type { GrantRecipientRead } from "../../access/types";
import type {
  QuestionAccessRead,
  QuestionCollaboratorRead,
} from "../api/questionAccessTypes";

/** Describe the permission source selected by the server. */
export function getQuestionAccessSource(
  person: QuestionCollaboratorRead,
): string {
  if (person.source === "direct") return "This question";
  if (person.source_restricted) return "Through a private collection";

  const collection = person.paths.find(
    (path) => path.level === person.effective,
  );
  return collection?.title
    ? `Through ${collection.title}`
    : "Through a collection";
}

/** Identify collaborators with additional permission details. */
export function hasAccessDetails(person: QuestionCollaboratorRead): boolean {
  const visibleSources = person.paths.length + Number(person.direct !== null);
  return visibleSources > 1 || (person.source_restricted && visibleSources > 0);
}

/** Check that both reads describe the same question grants. */
export function questionGrantsMatch(
  breakdown: QuestionAccessRead,
  grants: GrantRecipientRead[],
): boolean {
  if (breakdown.direct_count !== grants.length) return false;

  const grantLevels = new Map(
    grants.map((grant) => [grant.user_id, grant.access_level]),
  );
  const directPeople = breakdown.people.filter(
    (person) => person.direct !== null,
  );

  return (
    directPeople.length === grants.length &&
    directPeople.every(
      (person) => grantLevels.get(person.user_id) === person.direct,
    )
  );
}
