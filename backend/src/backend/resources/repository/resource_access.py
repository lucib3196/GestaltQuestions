from dataclasses import dataclass
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import Nullable, and_
from sqlmodel import Session, col, select

from backend.developer.model import DeveloperProfile
from backend.repository import SQLModelRepository
from backend.resources.models import Resource, ResourceAccess, ResourceType


@dataclass(frozen=True, slots=True)
class ResourceGrantSummary:
    """Describe a resource and its owner-visible direct grants."""

    resource: Resource
    grants: tuple[ResourceAccess, ...]


class ResourceAccessRepository(SQLModelRepository[ResourceAccess, BaseModel]):
    """Store and retrieve direct resource grants."""

    def __init__(self, session: Session) -> None:
        """Bind grant queries to the caller's session."""
        super().__init__(session, ResourceAccess)

    def get_grant(
        self,
        grantee_id: UUID,
        resource_id: UUID,
    ) -> ResourceAccess | None:
        """Retrieve a direct grant by developer profile ID."""
        statement = (
            select(ResourceAccess)
            .where(
                col(ResourceAccess.resource_id) == resource_id,
                col(ResourceAccess.granted_to_id) == grantee_id,
            )
            .execution_options(populate_existing=True)
        )

        return self._session.exec(statement).one_or_none()

    def get_grant_by_user_id(
        self,
        resource_id: UUID,
        user_id: UUID,
    ) -> ResourceAccess | None:
        """Retrieve a direct grant by account ID."""
        statement = (
            select(ResourceAccess)
            .join(
                DeveloperProfile,
                col(DeveloperProfile.id) == col(ResourceAccess.granted_to_id),
            )
            .where(
                col(ResourceAccess.resource_id) == resource_id,
                col(DeveloperProfile.user_id) == user_id,
            )
            .execution_options(populate_existing=True)
        )

        return self._session.exec(statement).one_or_none()

    def get_resource_with_grants(
        self,
        resource_id: UUID,
        actor_id: UUID,
        *,
        resource_type: ResourceType,
    ) -> ResourceGrantSummary | None:
        """Retrieve a resource and reveal direct grants only to its owner."""
        statement = (
            select(Resource, Nullable(ResourceAccess))
            .outerjoin(
                ResourceAccess,
                and_(
                    col(ResourceAccess.resource_id) == col(Resource.id),
                    col(Resource.owner_id) == actor_id,
                    col(ResourceAccess.granted_to_id) != actor_id,
                ),
            )
            .where(
                col(Resource.id) == resource_id,
                col(Resource.type) == resource_type,
            )
            .execution_options(populate_existing=True)
        )

        rows = self._session.exec(statement).all()

        if not rows:
            return None

        return ResourceGrantSummary(
            resource=rows[0][0],
            grants=tuple(grant for _, grant in rows if grant is not None),
        )
