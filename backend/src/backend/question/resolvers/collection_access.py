from typing import ClassVar, override
from uuid import UUID

from sqlalchemy import Nullable, and_, or_
from sqlalchemy.orm import aliased
from sqlmodel import Session, col, select
from sqlmodel.sql.expression import Select

from backend.collections.models import QuestionCollectionLink
from backend.developer.model import DeveloperProfile
from backend.resources import (
    AccessLevel,
    AccessLevelProvider,
    Resource,
    ResourceAccess,
    ResourceType,
)
from backend.resources.access.authorizer import ACCESS_RANK


class CollectionInheritancePolicy:
    """Map collection permissions to question permissions."""

    _levels: ClassVar[dict[AccessLevel, AccessLevel]] = {
        AccessLevel.VIEW: AccessLevel.VIEW,
        AccessLevel.EDIT: AccessLevel.EDIT,
        AccessLevel.FULL: AccessLevel.EDIT,
        AccessLevel.OWNER: AccessLevel.EDIT,
    }

    @classmethod
    def resolve(cls, level: AccessLevel | None) -> AccessLevel | None:
        """Return the permission delegated by this collection level."""
        return cls._levels.get(level) if level is not None else None


class CollectionQuestionAccessResolver(AccessLevelProvider[DeveloperProfile]):
    """Resolve access through owner-authorized contributions."""

    def __init__(self, session: Session) -> None:
        """Bind the resolver to the current session."""
        self._session = session

    @override
    def level_for(
        self,
        actor: DeveloperProfile,
        resource_id: UUID,
    ) -> AccessLevel | None:
        """Find the strongest permission across eligible memberships."""
        statement = (
            self.eligible_memberships(actor.id)
            .where(col(QuestionCollectionLink.question_id) == resource_id)
            .distinct()
        )
        inherited_levels = (
            CollectionInheritancePolicy.resolve(AccessLevel.OWNER if owner else level)
            for _, owner, level in self._session.exec(statement)
        )
        return max(
            (level for level in inherited_levels if level is not None),
            key=ACCESS_RANK.__getitem__,
            default=None,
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
                col(question.type) == ResourceType.QUESTION,
                col(collection.type) == ResourceType.COLLECTION,
                col(link.contributed_by_id) == col(question.owner_id),
                or_(owns, grant.is_not(None)),
            )
        )
