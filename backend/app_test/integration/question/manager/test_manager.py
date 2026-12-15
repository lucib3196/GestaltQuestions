"""Verify question creation, retrieval, edits, files, and resource validation."""

import json
from pathlib import PurePosixPath
from uuid import UUID, uuid4

import pytest
from sqlmodel import Session, select

from app_test.factories.question_factory import MakeQuestion, MakeQuestionPayload
from app_test.integration.question.manager.manager_helpers import (
    OPERATIONS,
    forbid_storage_access,
    run_operation,
)
from app_test.support.actors import DeveloperActor
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import QuestionCollectionCreate, QuestionCollectionLink
from backend.developer.model import DeveloperProfile
from backend.question import Question, QuestionRead, QuestionRepository, QuestionUpdate
from backend.question.manager import QuestionManager
from backend.resources import (
    AccessLevel,
    AccessManager,
    Resource,
    ResourceAccess,
    ResourceStatus,
    ResourceType,
)
from backend.resources.exceptions import ResourceNotFound
from backend.storage import FilePayload
from backend.utils import safe_dir_name


def expected_question_path(base_path: str, title: str, qid: UUID) -> str:
    """Return the documented storage prefix for the question."""
    slug = safe_dir_name(title, max_length=80)
    return f"{base_path.rstrip('/')}/questions/{slug}_{str(qid)[:8]}/"


@pytest.mark.parametrize(
    ("status", "ai_generated"),
    [
        pytest.param(None, False, id="default-status"),
        pytest.param(ResourceStatus.DRAFT, True, id="draft-ai-generated"),
        pytest.param(ResourceStatus.PUBLISHED, False, id="published"),
        pytest.param(ResourceStatus.ARCHIVED, False, id="archived"),
    ],
)
def test_create_commits_question_metadata_ownership_and_storage_path(
    question_manager: QuestionManager,
    db_session: Session,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
    status: ResourceStatus | None,
    ai_generated: bool,
) -> None:
    """Creation persists both rows, requested metadata, and the expected file prefix."""
    payload = make_question_payload(
        title="Committed question",
        topics=["math"],
        qType=["mc"],
        status=status,
        ai_generated=ai_generated,
        files=None,
    )
    resource, question = question_manager.create(manager_actor, payload.question)
    question_id = question.id
    expected_path = expected_question_path(
        manager_actor.storage_path, payload.question.title, question_id
    )
    assert resource.id == question_id
    with Session(db_session.get_bind()) as persisted:
        saved_resource = persisted.get(Resource, question_id)
        saved_question = persisted.get(Question, question_id)
        assert saved_resource is not None
        assert saved_question is not None
        assert saved_resource.id == saved_question.id
        assert saved_resource.owner_id == manager_actor.id
        assert saved_resource.status == (status or ResourceStatus.DRAFT)
        assert saved_question.title == payload.question.title
        assert saved_question.ai_generated is ai_generated
        assert [topic.name for topic in saved_question.topics] == ["math"]
        assert [qtype.name for qtype in saved_question.qType] == ["mc"]
        assert saved_question.storage_path == expected_path


@pytest.mark.asyncio
async def test_create_question_saves_initial_files(
    question_manager: QuestionManager,
    make_question_payload: MakeQuestionPayload,
    manager_actor: DeveloperProfile,
) -> None:
    """Initial files can be listed and read individually or as file payloads."""
    payload = make_question_payload()
    files = payload.files or []
    _, question = await question_manager.create_with_files(
        manager_actor, payload.question, files
    )
    expected_names = {file.filename for file in files}

    stored_paths = await question_manager.list_files(manager_actor, question.id)
    stored_files = await question_manager.read_all_files(manager_actor, question.id)

    assert {PurePosixPath(path).name for path in stored_paths} == expected_names
    assert {file.filename for file in stored_files} == expected_names
    assert (
        await question_manager.read_file(manager_actor, question.id, "question.html")
        == b"<p>Question</p>"
    )


def test_get_question_returns_metadata_and_relationships(
    question_manager: QuestionManager,
    make_question_payload: MakeQuestionPayload,
    manager_actor: DeveloperProfile,
) -> None:
    """The public get operation returns the resource and its question metadata."""
    payload = make_question_payload(
        title="Core operations question", topics=["calculus"], qType=["mc"]
    )
    _, created = question_manager.create(manager_actor, payload.question)

    resource, question = question_manager.get(manager_actor, created.id)
    result = QuestionRead.from_question(question)

    assert resource.id == result.id == created.id
    assert result.title == payload.question.title
    assert result.topics == ["calculus"]
    assert result.qType == ["mc"]
    assert result.created_by_id == resource.owner_id == manager_actor.id


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("filename", "new_content"),
    [
        ("question.html", "<p>Updated question</p>"),
        ("meta.json", {"difficulty": "hard"}),
    ],
)
async def test_read_write_and_delete_question_file(
    question_manager: QuestionManager,
    make_question_payload: MakeQuestionPayload,
    manager_actor: DeveloperProfile,
    filename: str,
    new_content: str | dict[str, str],
) -> None:
    payload = make_question_payload()

    _, question = await question_manager.create_with_files(
        manager_actor, payload.question, payload.files or []
    )

    await question_manager.write_file(manager_actor, question.id, filename, new_content)
    raw = await question_manager.read_file(manager_actor, question.id, filename)

    assert raw is not None
    if isinstance(new_content, dict):
        assert json.loads(raw.decode()) == new_content
    else:
        assert raw.decode() == new_content

    await question_manager.delete_file(manager_actor, question.id, filename)
    assert question.id

    assert (
        await question_manager.read_file(manager_actor, question.id, filename) is None
    )


@pytest.mark.asyncio
async def test_upload_files_adds_files_to_existing_question(
    question_manager: QuestionManager,
    make_question_payload: MakeQuestionPayload,
    manager_actor: DeveloperProfile,
) -> None:
    payload = make_question_payload(files=None)

    _, question = question_manager.create(manager_actor, payload.question)
    uploaded = [
        FilePayload(filename="server.js", content="console.log('ok')"),
        FilePayload(filename="client.js", content="console.log('client')"),
    ]

    saved_paths = await question_manager.upload_files(
        manager_actor, question.id, uploaded
    )
    stored_files = await question_manager.list_files(manager_actor, question.id)

    assert {PurePosixPath(path).name for path in saved_paths} == {
        file.filename for file in uploaded
    }
    assert {PurePosixPath(path).name for path in stored_files} == {
        file.filename for file in uploaded
    }
    for file in uploaded:
        assert (
            await question_manager.read_file(manager_actor, question.id, file.filename)
            == file.content.encode()
        )


@pytest.mark.asyncio
async def test_delete_question_removes_database_record_and_storage(
    question_manager: QuestionManager,
    question_repository: QuestionRepository,
    db_session: Session,
    collection_manager: CollectionManager,
    resource_grants: AccessManager[DeveloperProfile],
    dev_other: DeveloperActor,
    make_question_payload: MakeQuestionPayload,
    manager_actor: DeveloperProfile,
) -> None:
    payload = make_question_payload()

    _, question = await question_manager.create_with_files(
        manager_actor, payload.question, payload.files or []
    )
    storage_path = question.storage_path
    question_id = question.id
    _, collection = collection_manager.create(
        manager_actor, QuestionCollectionCreate(title="Question container")
    )
    collection_manager.add_question(manager_actor, collection.id, question_id)
    resource_grants.create(
        manager_actor, dev_other.profile, question_id, AccessLevel.VIEW
    )

    assert question.id is not None
    question_manager.delete(manager_actor, question.id)
    with pytest.raises(ResourceNotFound):
        question_manager.get(manager_actor, question.id)
    assert question_repository.get(question.id) is None
    assert storage_path is not None
    assert not question_manager.storage.storage.exists(storage_path)
    with Session(db_session.get_bind()) as persisted:
        assert persisted.get(Resource, question_id) is None
        assert (
            persisted.exec(
                select(ResourceAccess).where(ResourceAccess.resource_id == question_id)
            ).all()
            == []
        )
        assert (
            persisted.exec(
                select(QuestionCollectionLink).where(
                    QuestionCollectionLink.question_id == question_id
                )
            ).all()
            == []
        )
    assert collection_manager.get(manager_actor, collection.id)[1].id == collection.id


def test_stage_create_leaves_commit_to_caller(
    db_session: Session,
    question_manager: QuestionManager,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
) -> None:
    question_id = uuid4()
    payload = make_question_payload(status=ResourceStatus.PUBLISHED)

    resource, question = question_manager.stage_create(
        manager_actor, payload.question, resource_id=question_id
    )

    assert question.id == resource.id == question_id
    assert resource.status is ResourceStatus.PUBLISHED
    assert question.resource.owner_id == manager_actor.id
    assert question.storage_path
    db_session.rollback()
    assert db_session.get(Resource, question_id) is None
    with pytest.raises(ResourceNotFound):
        question_manager.get(manager_actor, question_id)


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
        QuestionUpdate(
            title="Renamed question", status=payload_status, topics=["analysis"]
        ),
        status=explicit_status,
    )
    with Session(db_session.get_bind()) as persisted:
        resource = persisted.get(Resource, question_id)
        saved = persisted.get(Question, question_id)
        assert resource is not None
        assert saved is not None
        assert resource.status == expected
        assert saved.title == "Renamed question"
        assert [topic.name for topic in saved.topics] == ["analysis"]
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


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", OPERATIONS)
@pytest.mark.parametrize("state", ["missing", "wrong-type", "missing-subtype"])
async def test_operations_reject_invalid_question_resources(
    question_manager: QuestionManager,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    manager_actor: DeveloperProfile,
    operation: str,
    state: str,
) -> None:
    """Every existing-question operation validates both shared and subtype rows."""
    question_id = uuid4()
    if state != "missing":
        db_session.add(
            Resource(
                id=question_id,
                owner_id=manager_actor.id,
                type=ResourceType.COLLECTION
                if state == "wrong-type"
                else ResourceType.QUESTION,
            )
        )
        db_session.commit()
    with (
        forbid_storage_access(question_manager, monkeypatch),
        pytest.raises(ResourceNotFound, match=str(question_id)),
    ):
        await run_operation(question_manager, operation, manager_actor, question_id)
