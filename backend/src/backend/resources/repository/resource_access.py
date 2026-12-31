from collections.abc import Sequence
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import and_
from sqlmodel import Session, col, select

from backend.repository import SQLModelRepository
from backend.resources.models import Resource, ResourceAccess, ResourceType


class ResourceAccessRepository(SQLModelRepository[ResourceAccess, BaseModel]):
    """Store and retrieve direct resource grants."""

    def __init__(self, session: Session) -> None:
        """Bind grant queries to the caller's session."""
        super().__init__(session, ResourceAccess)
        
    def get_grant(self, grantee_id: UUID, resource_id: UUID) -> ResourceAccess | None:
        """Retrieve the current direct grant for one recipient and resource."""
        statement = (
            select(ResourceAccess)
            .where(
                col(ResourceAccess.granted_to_id) == grantee_id,
                col(ResourceAccess.resource_id) == resource_id,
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
        ...

    def get_resource_with_grants(
        self, resource_id: UUID, owner_id: UUID, *, resource_type: ResourceType
    ) -> Sequence[tuple[Resource, ResourceAccess]]:
        statement = (
            select(Resource, ResourceAccess)
            .outerjoin(
                ResourceAccess,
                and_(
                    col(ResourceAccess.resource_id) == col(Resource.id),
                    col(Resource.owner_id) == owner_id,
                    col(ResourceAccess.granted_to_id) != owner_id,
                ),
            )
            .where(
                col(Resource.id) == resource_id,
                col(Resource.type) == resource_type,
            )
        )

        return self._session.exec(statement).all()

    
