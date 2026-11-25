from sqlmodel import Session

from backend.repository import SQLModelRepository
from backend.resources.models import Resource, ResourceAccess


class ResourceRepository(SQLModelRepository[Resource]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, Resource)


class ResourceAccessRepository(SQLModelRepository[ResourceAccess]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, ResourceAccess)
