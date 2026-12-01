from typing import Annotated

from fastapi import Depends

from backend.api.dependencies.core import SessionDep
from backend.developer.model import DeveloperProfile
from backend.resources.access.access import AccessManager
from backend.resources.repository.repositories import (
    ResourceAccessRepository,
    ResourceRepository,
)


def get_resource_repository(session: SessionDep) -> ResourceRepository:
    """Build the resource repository for this request."""
    return ResourceRepository(session)


def get_resource_grants(session: SessionDep) -> AccessManager[DeveloperProfile]:
    """Build the grant manager for this request."""
    return AccessManager(session, ResourceAccessRepository(session))


ResourceRepoDep = Annotated[ResourceRepository, Depends(get_resource_repository)]
ResourceGrantsDep = Annotated[
    AccessManager[DeveloperProfile], Depends(get_resource_grants)
]
