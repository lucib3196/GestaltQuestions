from typing import Annotated

from fastapi import Depends, HTTPException

from backend.api.dependencies.core import SessionDep
from backend.api.dependencies.users import CurrentUser
from backend.api.developer.dependencies.profiles import DeveloperProfileDependency
from backend.api.resources.dependencies import ResourceGrantsDep, ResourceRepoDep
from backend.authorization.profiles.exceptions import ProfileAccessDenied, ProfileNotSet
from backend.collections.bookmarks import CollectionBookmarkService
from backend.collections.manager.authorization import CollectionAuthorizer
from backend.collections.manager.manager import CollectionManager
from backend.collections.repository.collections import CollectionRepository
from backend.developer.model import DeveloperProfile


def get_collection_repository(session: SessionDep) -> CollectionRepository:
    """Build the collection repository for this request."""
    return CollectionRepository(session)


CollectionRepoDep = Annotated[CollectionRepository, Depends(get_collection_repository)]


def get_collection_bookmark_service(session: SessionDep) -> CollectionBookmarkService:
    """Build the bookmark service for this request."""
    return CollectionBookmarkService(session)


CollectionBookmarkDep = Annotated[
    CollectionBookmarkService, Depends(get_collection_bookmark_service)
]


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


async def get_collection_reader(
    current_user: CurrentUser, profiles: DeveloperProfileDependency
) -> DeveloperProfile | None:
    """Resolve a developer profile when the signed-in reader has one."""
    try:
        return await profiles.get_profile(current_user)
    except (ProfileAccessDenied, ProfileNotSet):
        return None


CollectionReaderDep = Annotated[DeveloperProfile | None, Depends(get_collection_reader)]


def require_collection_actor(reader: CollectionReaderDep) -> DeveloperProfile:
    """Require an existing developer profile for collection writes."""
    if reader is None:
        raise HTTPException(status_code=403, detail="Developer profile required")
    return reader


CollectionActorDep = Annotated[DeveloperProfile, Depends(require_collection_actor)]
