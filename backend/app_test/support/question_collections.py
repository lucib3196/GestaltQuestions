from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from sqlmodel import Session

from backend.collections.manager.authorization import CollectionAuthorizer
from backend.collections.manager.manager import CollectionManager
from backend.collections.repository.collections import CollectionRepository
from backend.resources.access.access import AccessManager
from backend.resources.repository.repositories import (
    ResourceAccessRepository,
    ResourceRepository,
)

if TYPE_CHECKING:
    from backend.question.collections import (
        QuestionCollectionAdapter,
        QuestionCollectionReader,
        QuestionCollectionService,
    )

    from backend.developer import DeveloperProfile


@pytest.fixture
def collection_manager(db_session: Session) -> CollectionManager:
    resources = ResourceRepository(db_session)
    grants = AccessManager(db_session, ResourceAccessRepository(db_session))
    return CollectionManager(
        session=db_session,
        repository=CollectionRepository(db_session),
        resources=resources,
        authorizer=CollectionAuthorizer(resources, grants),
    )


@pytest.fixture
def question_collection_service(
    db_session: Session,
) -> QuestionCollectionService[DeveloperProfile]:
    from backend.question.collections import QuestionCollectionService

    return QuestionCollectionService(session=db_session)


@pytest.fixture
def question_collection_adapter(db_session: Session) -> QuestionCollectionAdapter:
    from backend.question.collections import QuestionCollectionAdapter

    return QuestionCollectionAdapter(db_session)


@pytest.fixture
def question_collection_reader(
    db_session: Session,
) -> QuestionCollectionReader[DeveloperProfile]:
    from backend.question.collections import QuestionCollectionReader

    return QuestionCollectionReader(db_session)
