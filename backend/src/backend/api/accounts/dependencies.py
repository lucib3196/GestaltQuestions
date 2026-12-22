from typing import Annotated

from fastapi import Depends, HTTPException
from starlette import status

from backend.accounts import UserManager
from backend.authorization.profiles.exceptions import ProfileAccessDenied, ProfileNotSet
from backend.developer.model import DeveloperProfile
from backend.developer.profiles import DeveloperProfileService
from backend.api.dependencies.core import SessionDep

def get_user_mng(session: SessionDep) -> UserManager:
    return UserManager(
        session=session,
    )