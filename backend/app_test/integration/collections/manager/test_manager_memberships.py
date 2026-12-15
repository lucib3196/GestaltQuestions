"""Verify membership persistence and recovery from database failures."""

from uuid import uuid4

import pytest
from sqlmodel import Session

from app_test.factories.question_factory import MakeQuestion
from app_test.support.actors import DeveloperActor
from backend.collections.exceptions import (
    QuestionAlreadyInCollectionError,
    QuestionCollectionOperationError,
)
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import (
    Collection,
    QuestionCollectionCreate,
    QuestionCollectionLink,
)
from backend.question import Question
from backend.resources.models import Resource


def test_add_question_commits_membership(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
    make_question: MakeQuestion,
) -> None:
    question = make_question(dev_owner.profile)

    link = collection_manager.add_question(
        dev_owner.profile, owned_collection.id, question.id
    )

    assert link.question_id == question.id
    assert link.collection_id == owned_collection.id
    with Session(db_session.get_bind()) as persisted:
        assert (
            persisted.get(QuestionCollectionLink, (question.id, owned_collection.id))
            is not None
        )


def test_get_questions_returns_only_linked_questions(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    linked_question: Question,
    dev_owner: DeveloperActor,
    make_question: MakeQuestion,
) -> None:
    second = make_question(dev_owner.profile, title="Second question")
    unrelated = make_question(dev_owner.profile, title="Unrelated question")
    _, other_collection = collection_manager.create(
        dev_owner.profile, QuestionCollectionCreate(title="Other")
    )
    db_session.add_all(
        [
            QuestionCollectionLink(
                collection_id=owned_collection.id, question_id=second.id
            ),
            QuestionCollectionLink(
                collection_id=other_collection.id, question_id=unrelated.id
            ),
        ]
    )
    db_session.commit()

    questions = collection_manager.get_questions_in_collection(
        dev_owner.profile, owned_collection.id
    )

    assert len(questions) == 2
    assert {question.id for question in questions} == {linked_question.id, second.id}


def test_get_questions_returns_empty_for_collection_without_links(
    collection_manager: CollectionManager,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
) -> None:
    assert (
        collection_manager.get_questions_in_collection(
            dev_owner.profile, owned_collection.id
        )
        == []
    )


def test_remove_question_commits_only_membership_deletion(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    linked_question: Question,
    dev_owner: DeveloperActor,
) -> None:
    _, other_collection = collection_manager.create(
        dev_owner.profile, QuestionCollectionCreate(title="Other")
    )
    db_session.add(
        QuestionCollectionLink(
            collection_id=other_collection.id, question_id=linked_question.id
        )
    )
    db_session.commit()

    assert (
        collection_manager.remove_question(
            dev_owner.profile, owned_collection.id, linked_question.id
        )
        is True
    )

    with Session(db_session.get_bind()) as persisted:
        assert (
            persisted.get(
                QuestionCollectionLink, (linked_question.id, owned_collection.id)
            )
            is None
        )
        assert (
            persisted.get(
                QuestionCollectionLink, (linked_question.id, other_collection.id)
            )
            is not None
        )
        assert persisted.get(Question, linked_question.id) is not None
        assert persisted.get(Resource, linked_question.id) is not None


def test_remove_question_returns_false_for_absent_membership(
    collection_manager: CollectionManager,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
    make_question: MakeQuestion,
) -> None:
    question = make_question(dev_owner.profile)

    assert (
        collection_manager.remove_question(
            dev_owner.profile, owned_collection.id, question.id
        )
        is False
    )


def test_duplicate_question_raises_specific_error_and_session_recovers(
    collection_manager: CollectionManager,
    owned_collection: Collection,
    linked_question: Question,
    dev_owner: DeveloperActor,
    make_question: MakeQuestion,
) -> None:
    second = make_question(dev_owner.profile, title="Second question")

    with pytest.raises(
        QuestionAlreadyInCollectionError, match="already in this collection"
    ) as exc_info:
        collection_manager.add_question(
            dev_owner.profile, owned_collection.id, linked_question.id
        )

    assert exc_info.value.collection_title == owned_collection.title
    assert exc_info.value.question_title == linked_question.title
    assert [
        question.id
        for question in collection_manager.get_questions_in_collection(
            dev_owner.profile, owned_collection.id
        )
    ] == [linked_question.id]
    collection_manager.add_question(dev_owner.profile, owned_collection.id, second.id)
    assert {
        question.id
        for question in collection_manager.get_questions_in_collection(
            dev_owner.profile, owned_collection.id
        )
    } == {linked_question.id, second.id}


def test_missing_question_rolls_back_and_wraps_database_error(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
    make_question: MakeQuestion,
) -> None:
    question = make_question(dev_owner.profile)
    missing_id = uuid4()

    with pytest.raises(
        QuestionCollectionOperationError, match="Failed to add question to"
    ):
        collection_manager.add_question(
            dev_owner.profile, owned_collection.id, missing_id
        )

    collection_manager.add_question(dev_owner.profile, owned_collection.id, question.id)
    with Session(db_session.get_bind()) as persisted:
        assert (
            persisted.get(QuestionCollectionLink, (missing_id, owned_collection.id))
            is None
        )
        assert (
            persisted.get(QuestionCollectionLink, (question.id, owned_collection.id))
            is not None
        )
