from typing import Annotated

from fastapi import Depends

from backend.api.dependencies.core import SessionDep
from backend.api.resources.dependencies import ResourceGrantsDep, ResourceRepoDep
from backend.collections.manager.authorization import CollectionAuthorizer
from backend.collections.manager.manager import CollectionManager
from backend.collections.repository.collections import CollectionRepository


def get_collection_repository(session: SessionDep) -> CollectionRepository:
    """Build the collection repository for this request."""
    return CollectionRepository(session)


CollectionRepoDep = Annotated[CollectionRepository, Depends(get_collection_repository)]


def get_collection_manager(
    session: SessionDep,
    resources: ResourceRepoDep,
    repo: CollectionRepoDep,
    grants: ResourceGrantsDep,
) -> CollectionManager:
    """Build the collection manager with its repositories and authorizer."""
    return CollectionManager(
        session=session,
        resources=resources,
        repository=repo,
        authorizer=CollectionAuthorizer(resources, grants),
    )


CollectionManagerDep = Annotated[CollectionManager, Depends(get_collection_manager)]
