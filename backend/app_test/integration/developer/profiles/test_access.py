"""Verify role checks before a user receives a developer actor."""

import pytest

from backend.accounts import User
from backend.authorization.profiles import ProfileAccessDenied
from backend.developer.profiles import DeveloperProfileService


@pytest.mark.asyncio
async def test_get_profile_rejects_non_developer(
    developer_profile_service: DeveloperProfileService,
    student_user: User,
) -> None:
    """A student cannot obtain the developer profile required by question mutations."""
    with pytest.raises(ProfileAccessDenied):
        await developer_profile_service.get_profile(student_user.id)
