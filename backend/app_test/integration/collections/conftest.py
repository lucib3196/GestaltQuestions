from __future__ import annotations

from collections.abc import Generator
from sqlite3 import Connection
from typing import Any, Protocol

import pytest
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session

from app_test.factories.question_factory import MakeQuestion
from app_test.support.actors import DeveloperActor
from backend.collections.manager.authorization import CollectionAuthorizer
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import (
    Collection,
    QuestionCollectionCreate,
    QuestionCollectionLink,
)
from backend.collections.repository.collections import CollectionRepository
from backend.developer.model import DeveloperProfile
from backend.question import Question
from backend.resources import ResourceGrantManager
from backend.resources.repository import ResourceAccessRepository, ResourceRepository


@pytest.fixture
def collection_repo(db_session: Session) -> CollectionRepository:
    return CollectionRepository(db_session)


@pytest.fixture
def resources(db_session: Session) -> ResourceRepository:
    return ResourceRepository(db_session)


@pytest.fixture
def access(db_session: Session) -> ResourceGrantManager[DeveloperProfile]:
    return ResourceGrantManager(db_session, ResourceAccessRepository(db_session))


@pytest.fixture
def collection_manager(
    db_session: Session,
    collection_repo: CollectionRepository,
    resources: ResourceRepository,
) -> CollectionManager:
    return CollectionManager(
        session=db_session,
        repository=collection_repo,
        resources=resources,
        authorizer=CollectionAuthorizer(
            resources, ResourceAccessRepository(db_session)
        ),
    )


class MakeCollection(Protocol):
    def __call__(self, **overrides: Any) -> Collection: ...


@pytest.fixture
def make_collection(db_session: Session) -> MakeCollection:
    def make(**overrides: Any) -> Collection:
        collection = Collection(
            title=overrides.pop("title", "Collection"),
            **overrides,
        )
        db_session.add(collection)
        db_session.commit()
        db_session.refresh(collection)
        return collection

    return make


@pytest.fixture(autouse=True)
def enforce_foreign_keys(test_engine: Engine) -> Generator[None]:
    """Exercise the foreign key constraints used by the production database."""

    def enable(connection: Connection, _record: object, _proxy: object) -> None:
        """Enable constraints on every connection checked out for this test."""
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


@pytest.fixture
def owned_collection(
    collection_manager: CollectionManager, dev_owner: DeveloperActor
) -> Collection:
    """Create a draft owned by the default developer."""
    _, collection = collection_manager.create(
        dev_owner.profile, QuestionCollectionCreate(title="Practice")
    )
    return collection


@pytest.fixture
def linked_question(
    db_session: Session,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
    make_question: MakeQuestion,
) -> Question:
    """Seed a membership independently of the manager method being tested."""
    question = make_question(dev_owner.profile, title="Linked question")
    db_session.add(
        QuestionCollectionLink(
            collection_id=owned_collection.id, question_id=question.id
        )
    )
    db_session.commit()
    return question
