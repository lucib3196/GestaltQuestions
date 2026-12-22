from uuid import uuid4

import pytest
from sqlmodel import Session

from backend.question import (
    Question,
    QuestionCreate,
    QuestionNotFound,
    QuestionRepository,
    QuestionUpdate,
)
from backend.utils import convert_uuid


def test_add_leaves_commit_to_caller(
    question_repository: QuestionRepository, db_session: Session
) -> None:
    question = question_repository.add(Question(title="Addition"))
    question_id = convert_uuid(question.id)

    assert question_repository.get(question_id) is question

    db_session.rollback()
    assert question_repository.get(question_id) is None


def test_edit_and_delete_stage_record_changes(
    question_repository: QuestionRepository, db_session: Session
) -> None:
    question = question_repository.add(Question(title="Addition"))
    question_id = convert_uuid(question.id)
    db_session.commit()

    assert (
        question_repository.edit(question, QuestionUpdate(title="Multiplication"))
        is question
    )
    assert question_repository.to_read(question_id).title == "Multiplication"

    db_session.rollback()
    assert question_repository.to_read(question_id).title == "Addition"

    question_repository.delete(question)
    db_session.flush()
    assert question_repository.get(question_id) is None

    db_session.rollback()
    assert question_repository.get(question_id) is question


def test_create_record_with_relationships(
    question_repository: QuestionRepository, db_session: Session
) -> None:
    question = question_repository.create_record(
        QuestionCreate(
            title="Practice question",
            ai_generated=True,
            isAdaptive=True,
            topics=["math", "algebra"],
            qType=["mc", "num"],
        )
    )
    assert question not in db_session

    question_repository.add(question)
    question_id = convert_uuid(question.id)
    db_session.commit()
    db_session.expire_all()

    saved = question_repository.to_read(question_id)
    assert saved.id == question_id
    assert saved.title == "Practice question"
    assert saved.ai_generated
    assert saved.isAdaptive
    assert set(saved.topics) == {"math", "algebra"}
    assert set(saved.qType) == {"mc", "num"}


@pytest.mark.parametrize(
    ("update", "expected_topics", "expected_types"),
    [
        pytest.param(
            QuestionUpdate(topics=["MATH", "Algebra"]),
            {"math", "Algebra"},
            {"mc"},
            id="topics",
        ),
        pytest.param(
            QuestionUpdate(qType=["MC", "num"]),
            {"math"},
            {"mc", "num"},
            id="question-types",
        ),
        pytest.param(
            QuestionUpdate(topics=[], qType=[]),
            set(),
            set(),
            id="clear-relationships",
        ),
    ],
)
def test_edit_question_relationships(
    question_repository: QuestionRepository,
    db_session: Session,
    update: QuestionUpdate,
    expected_topics: set[str],
    expected_types: set[str],
) -> None:
    question = question_repository.create_record(
        QuestionCreate(title="Practice question", topics=["math"], qType=["mc"])
    )
    question_repository.add(question)
    question_id = convert_uuid(question.id)
    db_session.commit()

    question_repository.edit(question, update)
    db_session.commit()
    db_session.expire_all()

    saved = question_repository.to_read(question_id)
    assert saved.title == "Practice question"
    assert set(saved.topics) == expected_topics
    assert set(saved.qType) == expected_types


def test_set_question_path_fetches_record_and_stages_normalized_path(
    question_repository: QuestionRepository, db_session: Session
) -> None:
    question = question_repository.add(Question(title="Addition"))
    question_id = convert_uuid(question.id)
    db_session.commit()

    assert question.storage_path is None
    assert question_repository.set_path(question_id, "/test//") is question
    assert question.storage_path == "/test/"

    db_session.rollback()
    saved = question_repository.get(question_id)
    assert saved is not None
    assert saved.storage_path is None


def test_set_question_path_raises_for_unknown_id(
    question_repository: QuestionRepository,
) -> None:
    question_id = uuid4()

    with pytest.raises(QuestionNotFound, match=str(question_id)):
        question_repository.set_path(question_id, "/test")
