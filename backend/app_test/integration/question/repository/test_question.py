from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest
from sqlmodel import Session, select

from app_test.factories.question_factory import MakeQuestion
from backend.question import (
    Question,
    QuestionCreate,
    QuestionNotFound,
    QuestionQTypeLink,
    QuestionRepository,
    QuestionTopicLink,
    QuestionType,
    QuestionUpdate,
    QuestionValidationError,
    Topic,
)
from backend.resources.models import Resource, ResourceType
from backend.utils import convert_uuid


@pytest.fixture
def question_resource(db_session: Session) -> Resource:
    """Stage the resource row backing a question without committing it."""
    resource = Resource(type=ResourceType.QUESTION)
    db_session.add(resource)
    db_session.flush()
    return resource


def test_add_leaves_commit_to_caller(
    question_repository: QuestionRepository,
    db_session: Session,
    question_resource: Resource,
) -> None:
    question = question_repository.add(
        Question(id=question_resource.id, title="Addition")
    )
    question_id = convert_uuid(question.id)

    assert question_repository.get(question_id) is question

    db_session.rollback()
    assert question_repository.get(question_id) is None


def test_edit_and_delete_stage_record_changes(
    question_repository: QuestionRepository,
    db_session: Session,
    question_resource: Resource,
) -> None:
    question = question_repository.add(
        Question(id=question_resource.id, title="Addition")
    )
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
    question_repository: QuestionRepository,
    db_session: Session,
    question_resource: Resource,
) -> None:
    question = question_repository.create_record(
        QuestionCreate(
            title="Practice question",
            ai_generated=True,
            isAdaptive=True,
            topics=["math", "algebra"],
            qType=["mc", "num"],
        ),
        resource_id=question_resource.id,
    )
    assert question.id == question_resource.id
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
    question_resource: Resource,
    update: QuestionUpdate,
    expected_topics: set[str],
    expected_types: set[str],
) -> None:
    question = question_repository.create_record(
        QuestionCreate(title="Practice question", topics=["math"], qType=["mc"]),
        resource_id=question_resource.id,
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
    question_repository: QuestionRepository,
    db_session: Session,
    question_resource: Resource,
) -> None:
    question = question_repository.add(
        Question(id=question_resource.id, title="Addition")
    )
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


def test_create_record_defaults_and_caller_owned_transaction(
    question_repository: QuestionRepository,
    question_resource: Resource,
    db_session: Session,
) -> None:
    """Building a question leaves persistence and commit to the caller."""
    question = question_repository.create_record(
        QuestionCreate(title="Default question"), resource_id=question_resource.id
    )
    question_id = question.id
    assert question_id == question_resource.id
    assert question not in db_session
    assert question.topics == question.qType == []
    assert question.isAdaptive is False
    assert question.ai_generated is False
    assert question.storage_type == "cloud"
    assert question.storage_path is None

    question_repository.add(question)
    db_session.flush()
    assert question_repository.get(question_id) is question
    db_session.rollback()
    assert question_repository.get(question_id) is None
    assert db_session.get(Resource, question_id) is None


def test_create_record_deduplicates_relationships_regardless_of_case(
    question_repository: QuestionRepository,
    question_resource: Resource,
    db_session: Session,
) -> None:
    """Repeated names produce one taxonomy link per topic or question type."""
    question = question_repository.create_record(
        QuestionCreate(
            title="Duplicate relationships",
            topics=["MATH", "math", "Algebra", "ALGEBRA"],
            qType=["MC", "mc", "num", "NUM"],
        ),
        resource_id=question_resource.id,
    )
    question_repository.add(question)
    db_session.commit()
    db_session.expire_all()
    relationships = question_repository.get_relationships(question.id)
    assert set(relationships.topics) == {"MATH", "Algebra"}
    assert len(relationships.topics) == 2
    assert set(relationships.qType) == {"mc", "num"}
    assert len(relationships.qType) == 2


@pytest.mark.parametrize("operation", ["create", "edit"])
@pytest.mark.parametrize("type_name", ["not-a-type", "tf"])
def test_unknown_question_type_is_rejected_without_mutating_question(
    question_repository: QuestionRepository,
    make_question: MakeQuestion,
    db_session: Session,
    operation: str,
    type_name: str,
) -> None:
    """Reject invalid names and unseeded types through the domain exception."""
    question = make_question(title="Original question")
    if type_name == "tf":
        catalog_entry = db_session.exec(
            select(QuestionType).where(QuestionType.name == type_name)
        ).one()
        db_session.delete(catalog_entry)
        db_session.commit()

    with pytest.raises(QuestionValidationError, match="Unknown question type"):
        if operation == "create":
            question_repository.create_record(
                QuestionCreate(title="Rejected question", qType=[type_name]),
                resource_id=uuid4(),
            )
        else:
            question_repository.edit(
                question,
                QuestionUpdate(
                    title="Rejected edit", topics=["new"], qType=[type_name]
                ),
            )

    assert question.title == "Original question"
    relationships = question_repository.get_relationships(question.id)
    assert list(relationships.topics) == ["math"]
    assert list(relationships.qType) == ["mc"]


@pytest.mark.parametrize(
    "update",
    [QuestionUpdate(), QuestionUpdate(title=None, ai_generated=None, isAdaptive=None)],
    ids=["omitted", "explicit-none"],
)
def test_edit_preserves_omitted_and_none_values(
    question_repository: QuestionRepository,
    make_question: MakeQuestion,
    db_session: Session,
    update: QuestionUpdate,
) -> None:
    """Optional update values preserve existing scalar and relationship fields."""
    question = make_question(title="Original", ai_generated=True, isAdaptive=True)
    assert question_repository.edit(question, update) is question
    db_session.flush()
    db_session.expire_all()
    saved = question_repository.to_read(question.id)
    assert saved.title == "Original"
    assert saved.ai_generated is True
    assert saved.isAdaptive is True
    assert list(saved.topics) == ["math"]
    assert list(saved.qType) == ["mc"]


def test_edit_false_values_and_relationship_changes_can_be_rolled_back(
    question_repository: QuestionRepository,
    make_question: MakeQuestion,
    db_session: Session,
) -> None:
    """False values are applied while scalar and taxonomy edits remain reversible."""
    question = make_question(ai_generated=True, isAdaptive=True)
    question_repository.edit(
        question,
        QuestionUpdate(ai_generated=False, isAdaptive=False, topics=[], qType=[]),
    )
    db_session.flush()
    saved = question_repository.to_read(question.id)
    assert saved.ai_generated is saved.isAdaptive is False
    assert saved.topics == saved.qType == []
    db_session.rollback()
    restored = question_repository.to_read(question.id)
    assert restored.ai_generated is restored.isAdaptive is True
    assert list(restored.topics) == ["math"]
    assert list(restored.qType) == ["mc"]


@pytest.mark.parametrize("update", [None, QuestionUpdate(title="Rejected")])
def test_edit_rejects_records_outside_the_session(
    question_repository: QuestionRepository,
    question_resource: Resource,
    update: QuestionUpdate | None,
) -> None:
    """Editing requires a record attached to the repository's session."""
    question = Question(id=question_resource.id, title="Unstaged")
    with pytest.raises(ValueError, match="attached to this session"):
        question_repository.edit(question, update)


@pytest.mark.parametrize("operation", ["preserve", "clear", "replace"])
def test_set_and_get_relationships(
    question_repository: QuestionRepository,
    make_question: MakeQuestion,
    db_session: Session,
    operation: str,
) -> None:
    """None preserves links, empty sequences clear them, and new values replace them."""
    question = make_question()
    topics = None
    question_types = None
    expected_topics, expected_types = ["math"], ["mc"]
    if operation == "clear":
        topics, question_types = [], []
        expected_topics, expected_types = [], []
    elif operation == "replace":
        topics = (Topic(name="physics"),)
        question_types = tuple(
            db_session.exec(
                select(QuestionType).where(QuestionType.name == "num")
            ).all()
        )
        expected_topics, expected_types = ["physics"], ["num"]
    assert (
        question_repository.set_relationships(
            question, topics=topics, question_types=question_types
        )
        is question
    )
    db_session.commit()
    db_session.expire_all()
    saved = question_repository.get_relationships(question.id)
    assert list(saved.topics) == expected_topics
    assert list(saved.qType) == expected_types


@pytest.mark.parametrize("path", ["relative//path///", Path("relative/path/")])
def test_set_path_accepts_strings_and_paths(
    question_repository: QuestionRepository,
    make_question: MakeQuestion,
    db_session: Session,
    path: str | Path,
) -> None:
    """Storage paths are persisted with normalized separators and one final slash."""
    question = make_question()
    question_repository.set_path(question.id, path)
    db_session.commit()
    db_session.expire_all()
    assert question_repository.to_read(question.id).storage_path == "relative/path/"


def test_get_returns_none_for_missing_question(
    question_repository: QuestionRepository,
) -> None:
    """An optional record lookup returns None for an unknown identifier."""
    assert question_repository.get(uuid4()) is None


def test_delete_removes_taxonomy_links_but_leaves_resource_to_manager(
    question_repository: QuestionRepository,
    make_question: MakeQuestion,
    db_session: Session,
) -> None:
    """Deleting the subtype cleans its links while the manager owns resource deletion."""
    question = make_question()
    question_id = question.id
    question_repository.delete(question)
    db_session.flush()
    assert question_repository.get(question_id) is None
    assert db_session.exec(select(QuestionTopicLink)).all() == []
    assert db_session.exec(select(QuestionQTypeLink)).all() == []
    assert db_session.get(Resource, question_id) is not None
