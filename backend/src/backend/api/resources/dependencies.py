from typing import Annotated

from fastapi import Depends

from backend.api.dependencies.core import SessionDep
from backend.developer.model import DeveloperProfile
from backend.resources import ResourceGrantManager
from backend.resources.repository import ResourceAccessRepository, ResourceRepository


def get_resource_repository(session: SessionDep) -> ResourceRepository:
    """Build the resource repository for this request."""
    return ResourceRepository(session)


def get_resource_access_repository(session: SessionDep) -> ResourceAccessRepository:
    """Read direct grants in the request's database session."""
    return ResourceAccessRepository(session)


ResourceRepoDep = Annotated[ResourceRepository, Depends(get_resource_repository)]
ResourceAccessRepoDep = Annotated[
    ResourceAccessRepository, Depends(get_resource_access_repository)
]


def get_resource_grants(
    session: SessionDep, grants: ResourceAccessRepoDep
) -> ResourceGrantManager[DeveloperProfile]:
    """Build the grant manager with the request's grant repository."""
    return ResourceGrantManager(session, grants)


ResourceGrantsDep = Annotated[
    ResourceGrantManager[DeveloperProfile], Depends(get_resource_grants)
]
