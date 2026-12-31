from uuid import UUID

from pydantic import BaseModel
from sqlmodel import Session

from backend.repository import SQLModelRepository
from backend.resources.models import Resource


class ResourceRepository(SQLModelRepository[Resource, BaseModel]):
    """Store shared resource records and read current authorization data."""

    def __init__(self, session: Session) -> None:
        """Bind resource queries to the caller's session."""
        super().__init__(session, Resource)

    def get_for_authorization(self, resource_id: UUID) -> Resource | None:
        """Refresh the resource so access checks use current ownership and type."""
        return self._session.get(Resource, resource_id, populate_existing=True)
