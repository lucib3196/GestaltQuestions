from typing import ClassVar, override
from uuid import UUID

from sqlmodel import Session, col

from backend.collections.models import QuestionCollectionLink
from backend.developer.model import DeveloperProfile
from backend.question.queries.memberships import QuestionCollectionMemberships
from backend.resources import AccessLevel, AccessLevelProvider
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
        actor: DeveloperProfile | None,
        resource_id: UUID,
    ) -> AccessLevel | None:
        """Find the strongest permission across eligible memberships."""
        if actor is None:
            return None
        statement = (
            QuestionCollectionMemberships.eligible_memberships(actor.id)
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
