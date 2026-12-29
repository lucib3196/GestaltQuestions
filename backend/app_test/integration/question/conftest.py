"""Provide real actors, grants, collections, and stored questions to manager tests."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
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
from backend.question import Question, QuestionRepository
from backend.question.manager import QuestionManager
from backend.question.manager.authorizer import QuestionAuthorizer
from backend.question.resolvers.collection_access import (
    CollectionQuestionAccessResolver,
)
from backend.question.resolvers.question_access import QuestionAccessResolver
from backend.question.storage import QuestionStorage
from backend.resources import (
    DirectAccessProvider,
    Resource,
    ResourceGrantManager,
    ResourceType,
)
from backend.resources.repository import ResourceAccessRepository, ResourceRepository
from backend.runtime import RuntimeSync
from backend.runtime.repository import QuestionRuntimeRepository
from backend.storage import FilePayload, Storage


@pytest.fixture
def question_repository(
    db_session: Session,
    seed_qtypes: None,  # noqa: ARG001
) -> QuestionRepository:
    return QuestionRepository(db_session)


@pytest.fixture
def question_file_service(
    raw_storage: Storage,
    db_session: Session,
) -> QuestionStorage:
    return QuestionStorage.from_session(raw_storage, db_session)


@pytest.fixture
def question_auth(
    db_session: Session,
) -> QuestionAuthorizer:
    """Build the question authorizer with both permission sources."""
    resources = ResourceRepository(db_session)

    direct = DirectAccessProvider[DeveloperProfile](
        resources,
        ResourceAccessRepository(db_session),
        resource_type=ResourceType.QUESTION,
    )
    inherited = CollectionQuestionAccessResolver(db_session)
    access = QuestionAccessResolver(
        direct=direct,
        inherited=inherited,
    )
    return QuestionAuthorizer(access)


@pytest.fixture
def question_manager(
    db_session: Session,
    question_file_service: QuestionStorage,
    question_repository: QuestionRepository,
    question_auth: QuestionAuthorizer,
) -> QuestionManager:
    resources = ResourceRepository(db_session)
    return QuestionManager(
        session=db_session,
        storage=question_file_service,
        repository=question_repository,
        resources=resources,
        runtime_sync=RuntimeSync(db_session, QuestionRuntimeRepository(db_session)),
        authorizer=question_auth,
    )


@pytest.fixture
def storage_base_path(raw_storage: Storage, tmp_path: Path) -> str:
    if raw_storage.get_storage_type() == "local":
        return (tmp_path / "developers" / "user-1").as_posix()
    return "developers/user-1"


@pytest.fixture
def manager_actor(
    dev_owner: DeveloperActor, storage_base_path: str
) -> DeveloperProfile:
    """Give the owner the isolated storage path used by manager tests."""
    dev_owner.profile.storage_path = storage_base_path
    return dev_owner.profile


@pytest.fixture
def resource_grants(db_session: Session) -> ResourceGrantManager[DeveloperProfile]:
    """Use real grants stored in the current test's database."""
    return ResourceGrantManager(db_session, ResourceAccessRepository(db_session))


@pytest.fixture
def collection_manager(
    db_session: Session,
) -> CollectionManager:
    """Build a real collection manager for question membership and sharing."""
    resources = ResourceRepository(db_session)
    return CollectionManager(
        session=db_session,
        repository=CollectionRepository(db_session),
        resources=resources,
        authorizer=CollectionAuthorizer(
            resources, ResourceAccessRepository(db_session)
        ),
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
