import json
from pathlib import PurePosixPath
from uuid import UUID, uuid4

import pytest
from sqlmodel import Session, select

from app_test.factories.question_factory import MakeQuestionPayload
from app_test.support.developer import DeveloperActor
from backend.developer.model import DeveloperProfile
from backend.question import Question, QuestionRepository, QuestionUpdate, Status
from backend.question.manager import QuestionManager
from backend.question.manager.exceptions import QuestionCreationError, QuestionNotFound
from backend.question.storage import FileOperationError, QuestionStorage
from backend.resources.authorizer.authorizer import ResourceAuthorizer
from backend.resources.exceptions import ResourceAccessDenied, ResourceNotFound
from backend.resources.models import AccessLevel, Resource, ResourceStatus
from backend.storage import FileData
from backend.utils import safe_dir_name


class OwnerAccess:
    def __init__(self, session: Session) -> None:
        self._session = session

    def effective_level(
        self, actor: DeveloperProfile, resource_id: UUID
    ) -> AccessLevel | None:
        resource = self._session.get(Resource, resource_id)
        if resource is not None and resource.owner_id == actor.id:
            return AccessLevel.OWNER
        return None


@pytest.fixture
def question_actor(
    dev_owner: DeveloperActor, storage_base_path: str
) -> DeveloperProfile:
    dev_owner.profile.storage_path = storage_base_path
    return dev_owner.profile


@pytest.fixture
def question_manager(
    db_session: Session,
    question_file_service: QuestionStorage,
    question_repository: QuestionRepository,
) -> QuestionManager:
    return QuestionManager(
        session=db_session,
        storage=question_file_service,
        repository=question_repository,
        authorizer=ResourceAuthorizer(OwnerAccess(db_session)),
    )


def expected_question_path(base_path: str, title: str, qid: UUID) -> str:
    slug = safe_dir_name(title, max_length=80)
    return f"{base_path.rstrip('/')}/questions/{slug}_{str(qid)[:8]}/"


async def assert_file_is_unreadable(
    question_manager: QuestionManager,
    actor: DeveloperProfile,
    question_id: UUID,
    filename: str,
) -> None:
    try:
        result = await question_manager.read_file(actor, question_id, filename)
    except FileOperationError:
        return

    assert result is None


def test_create_question_sets_storage_path(
    question_manager: QuestionManager,
    question_repository: QuestionRepository,
    make_question_payload: MakeQuestionPayload,
    question_actor: DeveloperProfile,
) -> None:
    payload = make_question_payload()

    resource, question = question_manager.create(question_actor, payload.question)

    assert question.id
    assert question.storage_path == expected_question_path(
        question_actor.storage_path,
        payload.question.title,
        question.id,
    )
    assert question_repository.get(question.id) == question
    assert question.id == resource.id
    assert question.created_by_id == resource.owner_id == question_actor.id


@pytest.mark.asyncio
async def test_create_question_saves_initial_files(
    question_manager: QuestionManager,
    make_question_payload: MakeQuestionPayload,
    question_actor: DeveloperProfile,
) -> None:
    payload = make_question_payload()

    _, question = await question_manager.create_with_files(
        question_actor, payload.question, payload.files or []
    )

    stored_files = await question_manager.list_files(question_actor, question.id)

    assert {PurePosixPath(path).name for path in stored_files} == {
        file.filename for file in payload.files or []
    }


@pytest.mark.asyncio
async def test_create_rolls_back_record_and_files_when_commit_fails(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    question_manager: QuestionManager,
    question_repository: QuestionRepository,
    make_question_payload: MakeQuestionPayload,
    question_actor: DeveloperProfile,
) -> None:
    payload = make_question_payload()
    staged_question: tuple[UUID, str] | None = None

    def fail_commit() -> None:
        nonlocal staged_question
        question = db_session.exec(select(Question)).one()
        assert question.id is not None
        assert question.storage_path is not None
        question_file = f"{question.storage_path}question.html"
        assert question_manager.storage.storage.exists(question_file)
        staged_question = question.id, question_file
        raise RuntimeError("commit failed")

    with monkeypatch.context() as patch:
        patch.setattr(db_session, "commit", fail_commit)
        with pytest.raises(QuestionCreationError, match="commit failed"):
            await question_manager.create_with_files(
                question_actor, payload.question, payload.files or []
            )

    assert staged_question is not None
    question_id, question_file = staged_question
    assert question_repository.get(question_id) is None
    assert not question_manager.storage.storage.exists(question_file)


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
    question_actor: DeveloperProfile,
    filename: str,
    new_content: str | dict[str, str],
) -> None:
    payload = make_question_payload()

    _, question = await question_manager.create_with_files(
        question_actor, payload.question, payload.files or []
    )

    await question_manager.write_file(
        question_actor, question.id, filename, new_content
    )
    raw = await question_manager.read_file(question_actor, question.id, filename)

    assert raw is not None
    if isinstance(new_content, dict):
        assert json.loads(raw.decode()) == new_content
    else:
        assert raw.decode() == new_content

    await question_manager.delete_file(question_actor, question.id, filename)
    assert question.id

    await assert_file_is_unreadable(
        question_manager, question_actor, question.id, filename
    )


@pytest.mark.asyncio
async def test_upload_files_adds_files_to_existing_question(
    question_manager: QuestionManager,
    make_question_payload: MakeQuestionPayload,
    question_actor: DeveloperProfile,
) -> None:
    payload = make_question_payload(files=None)

    _, question = question_manager.create(question_actor, payload.question)
    uploaded = [
        FileData(filename="server.js", content="console.log('ok')"),
        FileData(filename="client.js", content="console.log('client')"),
    ]

    saved_paths = await question_manager.upload_files(
        question_actor, question.id, uploaded
    )
    stored_files = await question_manager.list_files(question_actor, question.id)

    assert {PurePosixPath(path).name for path in saved_paths} == {
        file.filename for file in uploaded
    }
    assert {PurePosixPath(path).name for path in stored_files} == {
        file.filename for file in uploaded
    }


def test_edit_question_updates_metadata_and_status(
    question_manager: QuestionManager,
    make_question_payload: MakeQuestionPayload,
    question_actor: DeveloperProfile,
) -> None:
    payload = make_question_payload()

    _, question = question_manager.create(question_actor, payload.question)

    resource, _ = question_manager.edit(
        question_actor,
        question.id,
        QuestionUpdate(title="Updated title", topics=["math"], status=Status.PUBLISHED),
    )
    updated = question_manager.read_details(question.id)

    assert resource.status is ResourceStatus.PUBLISHED
    assert updated.status is Status.PUBLISHED

    assert updated.title == "Updated title"
    assert updated.topics == ["math"]


@pytest.mark.asyncio
async def test_delete_question_removes_database_record_and_storage(
    question_manager: QuestionManager,
    question_repository: QuestionRepository,
    make_question_payload: MakeQuestionPayload,
    question_actor: DeveloperProfile,
) -> None:
    payload = make_question_payload()

    _, question = await question_manager.create_with_files(
        question_actor, payload.question, payload.files or []
    )
    storage_path = question.storage_path

    assert question.id is not None
    question_manager.delete(question_actor, question.id)
    with pytest.raises(ResourceNotFound):
        question_manager.get(question_actor, question.id)
    assert question_repository.get(question.id) is None
    assert storage_path is not None
    assert not question_manager.storage.storage.exists(storage_path)


def test_get_question_raises_for_missing_question(
    question_manager: QuestionManager,
) -> None:
    missing_id = UUID(int=0)

    with pytest.raises(QuestionNotFound):
        question_manager.get_record(missing_id)


def test_stage_create_leaves_commit_to_caller(
    db_session: Session,
    question_manager: QuestionManager,
    question_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
) -> None:
    question_id = uuid4()
    payload = make_question_payload(status=Status.PUBLISHED)

    resource, question = question_manager.stage_create(
        question_actor, payload.question, resource_id=question_id
    )

    assert question.id == resource.id == question_id
    assert resource.status is ResourceStatus.PUBLISHED
    assert question.created_by_id == question_actor.id
    assert question.storage_path
    db_session.rollback()
    assert db_session.get(Resource, question_id) is None
    with pytest.raises(QuestionNotFound):
        question_manager.get_record(question_id)


@pytest.mark.asyncio
async def test_delete_restores_files_when_commit_fails(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    question_manager: QuestionManager,
    question_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
) -> None:
    payload = make_question_payload()
    resource, question = await question_manager.create_with_files(
        question_actor, payload.question, payload.files or []
    )
    resource_id = resource.id
    path = question.storage_path

    def fail_commit() -> None:
        assert not question_manager.storage.storage.exists(path)
        raise RuntimeError("commit failed")

    with monkeypatch.context() as patch:
        patch.setattr(db_session, "commit", fail_commit)
        with pytest.raises(RuntimeError, match="commit failed"):
            question_manager.delete(question_actor, resource_id)

    assert db_session.get(Resource, resource_id) is not None
    assert question_manager.get_record(resource_id) is not None
    assert (
        await question_manager.read_file(question_actor, resource_id, "question.html")
        == b"<p>Question</p>"
    )


@pytest.mark.asyncio
async def test_non_owner_cannot_read_files(
    question_manager: QuestionManager,
    question_actor: DeveloperProfile,
    dev_other: DeveloperActor,
    make_question_payload: MakeQuestionPayload,
) -> None:
    resource, _ = question_manager.create(
        question_actor, make_question_payload().question
    )

    with pytest.raises(ResourceAccessDenied, match="Requires view access"):
        await question_manager.read_all_files(dev_other.profile, resource.id)
