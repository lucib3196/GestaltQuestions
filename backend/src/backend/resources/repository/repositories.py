from uuid import UUID

from pydantic import BaseModel
from sqlmodel import Session, col, select

from backend.repository import SQLModelRepository
from backend.resources.models import Resource, ResourceAccess


class ResourceRepository(SQLModelRepository[Resource, BaseModel]):
    """Store shared resource records and read current authorization data."""

    def __init__(self, session: Session) -> None:
        """Bind resource queries to the caller's session."""
        super().__init__(session, Resource)

    def get_for_authorization(self, resource_id: UUID) -> Resource | None:
        """Refresh the resource so access checks use current ownership and type."""
        return self._session.get(Resource, resource_id, populate_existing=True)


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
