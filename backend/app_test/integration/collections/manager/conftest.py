"""Arrange persisted manager test data using the existing component fixtures."""

from collections.abc import Generator
from sqlite3 import Connection

import pytest
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session

from app_test.factories.question_factory import MakeQuestion
from app_test.support.actors import DeveloperActor
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import (
    Collection,
    QuestionCollectionCreate,
    QuestionCollectionLink,
)
from backend.question import Question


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
