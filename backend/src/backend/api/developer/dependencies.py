"""Provide developer profiles, request identities, and role access dependencies."""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException
from starlette import status

from backend.api.accounts.dependencies import CurrentUser, UserManagerDependeny
from backend.api.dependencies import SessionDep
from backend.api.storage.dependencies import StorageDependency
from backend.authorization.policies import RoleAccessPolicy
from backend.authorization.profiles.exceptions import ProfileAccessDenied, ProfileNotSet
from backend.authorization.roles import UserRoles
from backend.developer.model import DeveloperProfile
from backend.developer.profiles import DeveloperProfileService


def get_developer_profile_service(
    session: SessionDep,
    storage: StorageDependency,
    user_manager: UserManagerDependeny,
) -> DeveloperProfileService:
    """Build the developer profile service for this request."""
    return DeveloperProfileService(
        session=session, storage=storage, user_manager=user_manager
    )


DeveloperProfileDependency = Annotated[
    DeveloperProfileService, Depends(get_developer_profile_service)
]


async def get_developer_reader(
    current_user: CurrentUser,
    profiles: DeveloperProfileDependency,
) -> DeveloperProfile | None:
    """Resolve the signed-in user's developer profile when available."""
    try:
        return await profiles.get_profile(current_user)
    except (ProfileAccessDenied, ProfileNotSet):
        return None


DeveloperReaderDep = Annotated[DeveloperProfile | None, Depends(get_developer_reader)]


def require_developer_actor(reader: DeveloperReaderDep) -> DeveloperProfile:
    """Require a developer profile for this request."""
    if reader is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Developer profile required"
        )
    return reader


DeveloperActorDep = Annotated[DeveloperProfile, Depends(require_developer_actor)]


async def require_developer_profile(
    profiles: DeveloperProfileDependency,
    user_id: str | UUID,
) -> DeveloperProfile:
    """Resolve an account to an existing developer profile."""
    try:
        return await profiles.get_profile(user_id)
    except ProfileAccessDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except ProfileNotSet as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


async def get_developer_recipient(
    target_user_id: UUID,
    profiles: DeveloperProfileDependency,
) -> DeveloperProfile:
    """Resolve a target account to its developer profile."""
    return await require_developer_profile(profiles, target_user_id)


DeveloperRecipientDep = Annotated[
    DeveloperProfile,
    Depends(get_developer_recipient),
]


def get_developer_role_access(user_manager: UserManagerDependeny) -> RoleAccessPolicy:
    return RoleAccessPolicy(
        user_manager=user_manager,
        allowed_roles=[UserRoles.DEVELOPER],
        access_name="Developer",
    )


DeveloperRoleAccess = Annotated[
    RoleAccessPolicy,
    Depends(get_developer_role_access),
]

__all__ = [
    "DeveloperActorDep",
    "DeveloperProfileDependency",
    "DeveloperReaderDep",
    "DeveloperRecipientDep",
    "DeveloperRoleAccess",
    "get_developer_profile_service",
    "get_developer_reader",
    "get_developer_recipient",
    "get_developer_role_access",
    "require_developer_actor",
    "require_developer_profile",
]
