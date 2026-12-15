"""Verify each question-manager operation persists its own changes."""

import pytest
from sqlmodel import Session, select

from app_test.factories.question_factory import MakeQuestion, MakeQuestionPayload
from app_test.support.actors import DeveloperActor
from backend.developer import DeveloperProfileError
from backend.developer.model import DeveloperProfile
from backend.question import Question, QuestionUpdate
from backend.question.exceptions import QuestionValidationError
from backend.question.manager import QuestionManager
from backend.resources import Resource, ResourceStatus, ResourceType


@pytest.mark.parametrize("status", list(ResourceStatus))
def test_create_commits_resource_and_question_with_requested_status(
    question_manager: QuestionManager,
    db_session: Session,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
    status: ResourceStatus,
) -> None:
    """Creation persists metadata, ownership, relationships, and requested status."""
    payload = make_question_payload(
        title="Committed question", status=status, qType=["mc"]
    )
    resource, question = question_manager.create(manager_actor, payload.question)
    question_id = question.id
    with Session(db_session.get_bind()) as persisted:
        saved_resource = persisted.get(Resource, question_id)
        saved_question = persisted.get(Question, question_id)
        assert saved_resource is not None
        assert saved_question is not None
        assert resource.id == saved_resource.id == saved_question.id
        assert saved_resource.owner_id == manager_actor.id
        assert saved_resource.status == status
        assert saved_question.title == "Committed question"
        assert [topic.name for topic in saved_question.topics] == ["math"]
        assert [qtype.name for qtype in saved_question.qType] == ["mc"]
        assert saved_question.storage_path == question.storage_path


@pytest.mark.parametrize(
    ("payload_status", "explicit_status", "expected"),
    [
        (ResourceStatus.PUBLISHED, None, ResourceStatus.PUBLISHED),
        (ResourceStatus.PUBLISHED, ResourceStatus.ARCHIVED, ResourceStatus.ARCHIVED),
    ],
)
def test_edit_commits_status_with_explicit_argument_taking_precedence(
    question_manager: QuestionManager,
    db_session: Session,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
    payload_status: ResourceStatus,
    explicit_status: ResourceStatus | None,
    expected: ResourceStatus,
) -> None:
    """An explicit status overrides payload status and does not move stored files."""
    _, question = question_manager.create(
        manager_actor, make_question_payload().question
    )
    question_id, original_path = question.id, question.storage_path
    question_manager.edit(
        manager_actor,
        question_id,
        QuestionUpdate(title="Renamed question", status=payload_status),
        status=explicit_status,
    )
    with Session(db_session.get_bind()) as persisted:
        resource = persisted.get(Resource, question_id)
        saved = persisted.get(Question, question_id)
        assert resource is not None
        assert saved is not None
        assert resource.status == expected
        assert saved.title == "Renamed question"
        assert saved.storage_path == original_path


@pytest.mark.parametrize("clear_relationships", [False, True], ids=["omitted", "empty"])
def test_edit_distinguishes_omitted_and_empty_relationships(
    question_manager: QuestionManager,
    db_session: Session,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
    clear_relationships: bool,
) -> None:
    """Omitted relationships survive an edit; explicit empty lists clear them."""
    payload = make_question_payload(topics=["math"], qType=["mc"])
    _, question = question_manager.create(manager_actor, payload.question)
    question_id = question.id
    update = (
        QuestionUpdate(topics=[], qType=[])
        if clear_relationships
        else QuestionUpdate(title="Metadata only")
    )
    question_manager.edit(manager_actor, question_id, update)
    with Session(db_session.get_bind()) as persisted:
        saved = persisted.get(Question, question_id)
        assert saved is not None
        assert [topic.name for topic in saved.topics] == (
            [] if clear_relationships else ["math"]
        )
        assert [qtype.name for qtype in saved.qType] == (
            [] if clear_relationships else ["mc"]
        )


def test_later_failed_edit_preserves_a_successfully_created_question(
    question_manager: QuestionManager,
    db_session: Session,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
) -> None:
    """A failing edit rolls back itself while preserving an earlier creation."""
    _, question = question_manager.create(
        manager_actor, make_question_payload(title="Original title").question
    )
    question_id = question.id
    with pytest.raises(QuestionValidationError, match="Unknown question type"):
        question_manager.edit(
            manager_actor,
            question_id,
            QuestionUpdate(title="Rejected title", qType=["unknown-question-type"]),
            status=ResourceStatus.PUBLISHED,
        )
    with Session(db_session.get_bind()) as persisted:
        resource = persisted.get(Resource, question_id)
        saved = persisted.get(Question, question_id)
        assert resource is not None
        assert saved is not None
        assert resource.status == ResourceStatus.DRAFT
        assert saved.title == "Original title"
    question_manager.edit(
        manager_actor, question_id, QuestionUpdate(title="Recovered title")
    )
    with Session(db_session.get_bind()) as persisted:
        saved = persisted.get(Question, question_id)
        assert saved is not None
        assert saved.title == "Recovered title"


def test_owned_listing_scopes_and_paginates_committed_questions(
    question_manager: QuestionManager,
    manager_actor: DeveloperProfile,
    dev_other: DeveloperActor,
    make_question: MakeQuestion,
    make_question_payload: MakeQuestionPayload,
) -> None:
    """Owned listing excludes another owner's question and follows UUID ordering."""
    owned_ids = []
    for title in ("First", "Second", "Third"):
        _, question = question_manager.create(
            manager_actor, make_question_payload(title=title).question
        )
        owned_ids.append(question.id)
    other = make_question(dev_other.profile)
    expected = sorted(owned_ids)
    assert [
        question.id for question in question_manager.list_owned_resource(manager_actor)
    ] == expected
    assert [
        question.id
        for question in question_manager.list_owned_resource(
            manager_actor, offset=1, limit=1
        )
    ] == expected[1:2]
    assert [
        question.id
        for question in question_manager.list_owned_resource(dev_other.profile)
    ] == [other.id]
    assert list(question_manager.list_owned_resource(manager_actor, offset=99)) == []


def test_invalid_creation_rolls_back_shared_resource_and_session_recovers(
    question_manager: QuestionManager,
    db_session: Session,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
) -> None:
    """Invalid taxonomy must not leave a resource without a question row."""
    payload = make_question_payload(qType=["unknown-question-type"])
    with pytest.raises(QuestionValidationError, match="Unknown question type"):
        question_manager.create(manager_actor, payload.question)
    with Session(db_session.get_bind()) as persisted:
        assert (
            persisted.exec(
                select(Resource).where(Resource.type == ResourceType.QUESTION)
            ).all()
            == []
        )
        assert persisted.exec(select(Question)).all() == []
    resource, question = question_manager.create(
        manager_actor, make_question_payload().question
    )
    assert question_manager.get(manager_actor, resource.id)[1].id == question.id


def test_missing_owner_storage_path_rejects_creation_without_database_changes(
    question_manager: QuestionManager,
    db_session: Session,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
) -> None:
    """Creation requires a storage path and remains usable once it is supplied."""
    original_path = manager_actor.storage_path
    manager_actor.storage_path = None
    db_session.commit()
    with pytest.raises(DeveloperProfileError, match="storage path is not set"):
        question_manager.create(manager_actor, make_question_payload().question)
    with Session(db_session.get_bind()) as persisted:
        assert (
            persisted.exec(
                select(Resource).where(Resource.type == ResourceType.QUESTION)
            ).all()
            == []
        )
        assert persisted.exec(select(Question)).all() == []
    manager_actor.storage_path = original_path
    db_session.commit()
    _, question = question_manager.create(
        manager_actor, make_question_payload().question
    )
    assert question.storage_path is not None
