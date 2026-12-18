from uuid import UUID

from sqlalchemy import or_
from sqlmodel import col, select
from sqlmodel.sql.expression import SelectOfScalar

from backend.question.resolvers.collection_access import (
    CollectionQuestionAccessResolver,
)
from backend.resources import Resource, ResourceAccess, ResourceStatus, ResourceType


class QuestionVisibility:
    """Build SQL queries for questions a reader may view."""

    @classmethod
    def visible_ids(cls, actor_id: UUID | None) -> SelectOfScalar[UUID]:
        """Select published questions plus those accessible to a developer."""
        published = col(Resource.status) == ResourceStatus.PUBLISHED
        statement = select(col(Resource.id)).where(
            col(Resource.type) == ResourceType.QUESTION
        )
        if actor_id is None:
            return statement.where(published)

        return statement.where(
            or_(
                published,
                col(Resource.owner_id) == actor_id,
                col(Resource.id).in_(cls._direct_ids(actor_id)),
                col(Resource.id).in_(cls._inherited_ids(actor_id)),
            )
        )

    @staticmethod
    def _direct_ids(actor_id: UUID) -> SelectOfScalar[UUID]:
        """Select resources directly shared with the developer."""
        return select(col(ResourceAccess.resource_id)).where(
            col(ResourceAccess.granted_to_id) == actor_id
        )

    @staticmethod
    def _inherited_ids(actor_id: UUID) -> SelectOfScalar[UUID]:
        """Include eligible contributions through any accessible collection."""
        memberships = CollectionQuestionAccessResolver.eligible_memberships(
            actor_id
        ).subquery()
        return select(memberships.c.question_id)
