from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from sqlmodel import Session

if TYPE_CHECKING:
    from backend.question.collections import (
        QuestionCollectionAdapter,
        QuestionCollectionReader,
        QuestionCollectionService,
    )

    from backend.developer import DeveloperProfile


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
