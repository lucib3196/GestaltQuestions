"""Provide real actors, grants, collections, and stored questions to manager tests."""

from collections.abc import Generator
from sqlite3 import Connection

import pytest
import pytest_asyncio
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session

from app_test.factories.question_factory import MakeQuestionPayload
from app_test.integration.question.manager.manager_helpers import INITIAL_FILES
from app_test.support.actors import DeveloperActor
from backend.collections.manager.authorization import CollectionAuthorizer
from backend.collections.manager.manager import CollectionManager
from backend.collections.repository.collections import CollectionRepository
from backend.developer.model import DeveloperProfile
from backend.question import Question
from backend.question.manager import QuestionManager
from backend.resources import AccessManager, Resource
from backend.resources.repository.repositories import (
    ResourceAccessRepository,
    ResourceRepository,
)
from backend.storage import FilePayload


@pytest.fixture
def manager_actor(
    dev_owner: DeveloperActor, storage_base_path: str
) -> DeveloperProfile:
    """Give the owner the isolated storage path used by manager tests."""
    dev_owner.profile.storage_path = storage_base_path
    return dev_owner.profile


@pytest.fixture
def resource_grants(db_session: Session) -> AccessManager[DeveloperProfile]:
    """Use real grants stored in the current test's database."""
    return AccessManager(db_session, ResourceAccessRepository(db_session))


@pytest.fixture
def collection_manager(
    db_session: Session, resource_grants: AccessManager[DeveloperProfile]
) -> CollectionManager:
    """Build a real collection manager for question membership and sharing."""
    resources = ResourceRepository(db_session)
    return CollectionManager(
        session=db_session,
        repository=CollectionRepository(db_session),
        resources=resources,
        authorizer=CollectionAuthorizer(resources, resource_grants),
    )


@pytest_asyncio.fixture
async def managed_question(
    question_manager: QuestionManager,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
) -> tuple[Resource, Question]:
    """Create the committed question and files used by permission and recovery tests."""
    return await question_manager.create_with_files(
        manager_actor,
        make_question_payload(title="Managed question").question,
        [
            FilePayload(filename=name, content=content)
            for name, content in INITIAL_FILES.items()
        ],
    )


@pytest.fixture(autouse=True)
def enforce_foreign_keys(test_engine: Engine) -> Generator[None]:
    """Exercise the production foreign-key constraints during manager operations."""

    def enable(connection: Connection, _record: object, _proxy: object) -> None:
        """Enable constraints before each test database connection is used."""
        connection.execute("PRAGMA foreign_keys = ON").close()
        cursor = connection.execute("PRAGMA foreign_keys")
        try:
            assert cursor.fetchone() == (1,)
        finally:
            cursor.close()

    event.listen(test_engine, "checkout", enable)
    try:
        yield
    finally:
        event.remove(test_engine, "checkout", enable)
