from datetime import datetime
from typing import Protocol
from uuid import UUID

import pytest
from sqlmodel import Session

from backend.collections.models import QuestionCollection, QuestionCollectionLink
from backend.question.models import Question
from backend.resources.models import Resource, ResourceStatus, ResourceType


class MakeTableQuestion(Protocol):
    """Build a question and its resource for a table test."""

    def __call__(
        self,
        owner_id: UUID | None = None,
        *,
        title: str = "Question",
        status: ResourceStatus = ResourceStatus.DRAFT,
        resource_type: ResourceType = ResourceType.QUESTION,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
        is_adaptive: bool = False,
        ai_generated: bool = False,
    ) -> Question: ...


class MakeTableCollection(Protocol):
    """Build a collection and link existing questions to it."""

    def __call__(
        self,
        owner_id: UUID,
        *questions: Question,
        status: ResourceStatus = ResourceStatus.DRAFT,
    ) -> QuestionCollection: ...


@pytest.fixture
def make_table_question(db_session: Session) -> MakeTableQuestion:
    """Provide question rows with the metadata stored on their resources."""

    def make(
        owner_id: UUID | None = None,
        *,
        title: str = "Question",
        status: ResourceStatus = ResourceStatus.DRAFT,
        resource_type: ResourceType = ResourceType.QUESTION,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
        is_adaptive: bool = False,
        ai_generated: bool = False,
    ) -> Question:
        resource = Resource(type=resource_type, owner_id=owner_id, status=status)
        if created_at is not None:
            resource.created_at = created_at
        if updated_at is not None:
            resource.updated_at = updated_at
        db_session.add(resource)
        db_session.flush()
        question = Question(
            id=resource.id,
            title=title,
            isAdaptive=is_adaptive,
            ai_generated=ai_generated,
        )
        db_session.add(question)
        db_session.commit()
        return question

    return make


@pytest.fixture
def make_table_collection(db_session: Session) -> MakeTableCollection:
    """Provide a resource-backed collection with selected question members."""

    def make(
        owner_id: UUID,
        *questions: Question,
        status: ResourceStatus = ResourceStatus.DRAFT,
    ) -> QuestionCollection:
        resource = Resource(
            type=ResourceType.COLLECTION, owner_id=owner_id, status=status
        )
        db_session.add(resource)
        db_session.flush()
        collection = QuestionCollection(id=resource.id, title="Question collection")
        db_session.add(collection)
        db_session.flush()
        db_session.add_all(
            QuestionCollectionLink(question_id=question.id, collection_id=collection.id)
            for question in questions
        )
        db_session.commit()
        return collection

    return make
