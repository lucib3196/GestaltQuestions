from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from sqlmodel import Session

from app_test.fakes import FakeStorage, FakeUserManager
from backend.authorization import ProfileOperationError
from backend.developer.profiles import DeveloperProfileService


@pytest.fixture
def fake_storage() -> FakeStorage:
    """Provide an in-memory storage dependency."""
    return FakeStorage()


@pytest.fixture
def fake_user_manager() -> FakeUserManager:
    """Provide an in-memory user dependency."""
    return FakeUserManager()


@pytest.fixture
def developer_profile_service(
    fake_storage: FakeStorage, fake_user_manager: FakeUserManager
) -> DeveloperProfileService:
    """Build the service without database setup."""
    return DeveloperProfileService(
        session=Mock(spec=Session),
        storage=fake_storage,
        user_manager=fake_user_manager,
    )


@pytest.mark.asyncio
async def test_generate_storage_path_uses_institution_slug(
    developer_profile_service: DeveloperProfileService,
    fake_user_manager: FakeUserManager,
) -> None:
    fake_user_manager.user = SimpleNamespace(id="abc-123")
    fake_user_manager.institution = SimpleNamespace(name="Cool School @ West")
    path = await developer_profile_service.generate_storage_path("abc-123")
    assert path == "cool_school_west/developers/abc-123/"


@pytest.mark.asyncio
async def test_generate_storage_path_raises_when_institution_missing(
    developer_profile_service: DeveloperProfileService,
    fake_user_manager: FakeUserManager,
) -> None:
    fake_user_manager.user = SimpleNamespace(id="abc-123")
    fake_user_manager.institution = None

    with pytest.raises(ProfileOperationError):
        await developer_profile_service.generate_storage_path("abc-123")
