from pydantic import BaseModel
from sqlmodel import Session

from backend.repository import SQLModelRepository
from backend.resources.models import Resource, ResourceAccess


class ResourceRepository(SQLModelRepository[Resource, BaseModel]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, Resource)


class ResourceAccessRepository(SQLModelRepository[ResourceAccess, BaseModel]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, ResourceAccess)
