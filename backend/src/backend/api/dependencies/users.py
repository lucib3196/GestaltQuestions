from typing import Annotated

from fastapi import Depends, HTTPException
from starlette import status

from backend.accounts import UserManager
from backend.authorization.profiles.exceptions import ProfileAccessDenied, ProfileNotSet
from backend.developer.model import DeveloperProfile
from backend.developer.profiles import DeveloperProfileService

from .auth import FireBaseToken
from .core import SessionDep
from .storage import StorageDependency


def get_user_mng(session: SessionDep) -> UserManager:
    return UserManager(
        session=session,
    )


def get_current_user_id(
    token: FireBaseToken,
) -> str:
    try:
        user_id = token.get("user_id", None)
        if user_id is None:
            raise HTTPException(
                detail="Failed to retrieve signed in user",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return user_id
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            detail=f"Failed to retrieve signed in user {e}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        ) from e


UserManagerDependeny = Annotated[UserManager, Depends(get_user_mng)]
CurrentUser = Annotated[str, Depends(get_current_user_id)]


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

__all__ = [
    "CurrentUser",
    "DeveloperActorDep",
    "DeveloperProfileDependency",
    "DeveloperReaderDep",
    "UserManagerDependeny",
    "get_current_user_id",
    "get_developer_profile_service",
    "get_developer_reader",
    "get_user_mng",
    "require_developer_actor",
]
