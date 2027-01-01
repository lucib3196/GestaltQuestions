"""Load the caller's collection paths for one incoming question page."""

from uuid import UUID

from sqlmodel import Session, col

from backend.collections.models import Collection, QuestionCollectionLink
from backend.question.access_breakdown.schemas import CollectionPathRead
from backend.question.queries.memberships import QuestionCollectionMemberships
from backend.question.resolvers.collection_access import CollectionInheritancePolicy
from backend.resources import AccessLevel
from backend.tables.exceptions import TableRowValidationError


def read_shared_paths(
    session: Session, actor_id: UUID, question_ids: list[UUID]
) -> dict[UUID, list[CollectionPathRead]]:
    """Translate eligible collection roles for the page in one read."""
    if not question_ids:
        return {}

    question_id = col(QuestionCollectionLink.question_id)
    collection_id = col(Collection.id)
    statement = (
        QuestionCollectionMemberships.eligible_memberships(actor_id)
        .join(Collection, collection_id == col(QuestionCollectionLink.collection_id))
        .add_columns(collection_id, col(Collection.title))
        .where(question_id.in_(question_ids))
        .distinct()
        .order_by(question_id, collection_id)
    )
    paths: dict[UUID, list[CollectionPathRead]] = {}
    for qid, owns, grant, cid, title in session.execute(statement).tuples():
        level = CollectionInheritancePolicy.resolve(
            AccessLevel.OWNER if owns else grant
        )
        if level is None:
            raise TableRowValidationError("Invalid incoming collection role")
        paths.setdefault(qid, []).append(
            CollectionPathRead(id=cid, title=title, level=level)
        )
    return paths
