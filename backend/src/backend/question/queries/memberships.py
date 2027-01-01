from uuid import UUID

from sqlalchemy import Nullable, and_, or_
from sqlalchemy.orm import aliased
from sqlalchemy.sql import ColumnElement
from sqlmodel import col, select
from sqlmodel.sql.expression import Select

from backend.collections.models import QuestionCollectionLink
from backend.resources import AccessLevel, Resource, ResourceAccess, ResourceType


class QuestionCollectionMemberships:
    """Build queries over contributions authorized by the current owner."""

    @staticmethod
    def eligible_link(
        question: type[Resource], collection: type[Resource]
    ) -> ColumnElement[bool]:
        """Require the recorded contributor to still own the linked question."""
        return and_(
            col(question.type) == ResourceType.QUESTION,
            col(collection.type) == ResourceType.COLLECTION,
            col(QuestionCollectionLink.contributed_by_id) == col(question.owner_id),
        )

    @staticmethod
    def eligible_memberships(
        actor_id: UUID,
    ) -> Select[tuple[UUID | None, bool | None, AccessLevel | None]]:
        """Select owner-contributed questions and the actor's collection rights."""
        link = QuestionCollectionLink
        question = aliased(Resource)
        collection = aliased(Resource)

        owns = col(collection.owner_id) == actor_id
        grant = col(ResourceAccess.access_level)

        return (
            select(col(link.question_id), Nullable(owns), Nullable(grant))
            .select_from(link)
            .join(
                question,
                col(question.id) == col(link.question_id),
            )
            .join(
                collection,
                col(collection.id) == col(link.collection_id),
            )
            .outerjoin(
                ResourceAccess,
                and_(
                    col(ResourceAccess.resource_id) == col(collection.id),
                    col(ResourceAccess.granted_to_id) == actor_id,
                ),
            )
            .where(
                QuestionCollectionMemberships.eligible_link(question, collection),
                or_(owns, grant.is_not(None)),
            )
        )
