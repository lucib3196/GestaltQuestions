"""Provide authentication, user management, and account lookup dependencies."""

from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin.auth import verify_id_token
from starlette import status

from backend.accounts import UserManager
from backend.accounts.users import UserLookup
from backend.api.dependencies import SessionDep

bearer_scheme = HTTPBearer(auto_error=False)


def get_firebase_token(
    token: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> dict | None:
    try:
        if not token:
            raise ValueError("No Token")
        return verify_id_token(token.credentials)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Not logged in or Invalid credentials {e!s}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e


FireBaseToken = Annotated[dict, Depends(get_firebase_token)]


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


def get_user_lookup(session: SessionDep) -> UserLookup:
    return UserLookup(session)


UserLookupDependency = Annotated[
    UserLookup,
    Depends(get_user_lookup),
]

__all__ = [
    "CurrentUser",
    "FireBaseToken",
    "UserLookupDependency",
    "UserManagerDependeny",
    "bearer_scheme",
    "get_current_user_id",
    "get_firebase_token",
    "get_user_lookup",
    "get_user_mng",
]
