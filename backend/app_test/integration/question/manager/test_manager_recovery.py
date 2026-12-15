"""Verify failed operations preserve committed database values and files."""

from typing import Any
from uuid import UUID

import pytest
from sqlmodel import Session, select

from app_test.factories.question_factory import MakeQuestionPayload
from app_test.integration.question.manager.manager_helpers import capture_state
from backend.developer import DeveloperProfileError
from backend.developer.model import DeveloperProfile
from backend.question import Question, QuestionRepository, QuestionUpdate
from backend.question.exceptions import QuestionValidationError
from backend.question.manager import QuestionManager
from backend.question.manager.exceptions import QuestionCreationError
from backend.question.storage import FileSaveError, StorageOperationError
from backend.resources import Resource, ResourceStatus, ResourceType
from backend.storage import FilePayload


def test_create_commit_failure_rolls_back_both_rows_and_session_recovers(
    question_manager: QuestionManager,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
) -> None:
    """An unsuccessful creation leaves neither shared nor subtype rows committed."""
    failed_id: UUID | None = None

    def fail_commit() -> None:
        """Record the pending question before simulating a database failure."""
        nonlocal failed_id
        failed_id = db_session.exec(select(Question)).one().id
        raise RuntimeError("simulated commit failure")

    with monkeypatch.context() as patch:
        patch.setattr(db_session, "commit", fail_commit)
        with pytest.raises(RuntimeError, match="simulated commit failure"):
            question_manager.create(manager_actor, make_question_payload().question)
    assert failed_id is not None
    with Session(db_session.get_bind()) as persisted:
        assert persisted.get(Resource, failed_id) is None
        assert persisted.get(Question, failed_id) is None
    resource, question = question_manager.create(
        manager_actor, make_question_payload(title="Recovered creation").question
    )
    with Session(db_session.get_bind()) as persisted:
        assert persisted.get(Resource, resource.id) is not None
        assert persisted.get(Question, question.id) is not None


@pytest.mark.asyncio
async def test_edit_commit_failure_preserves_database_and_files(
    question_manager: QuestionManager,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    manager_actor: DeveloperProfile,
    managed_question: tuple[Resource, Question],
) -> None:
    """A rejected edit preserves the earlier successful operation and its files."""
    _, question = managed_question
    question_id = question.id
    before = await capture_state(
        question_manager, db_session, manager_actor, question_id
    )

    def fail_commit() -> None:
        """Simulate the edit's database commit failing."""
        raise RuntimeError("simulated edit commit failure")

    with monkeypatch.context() as patch:
        patch.setattr(db_session, "commit", fail_commit)
        with pytest.raises(RuntimeError, match="simulated edit commit failure"):
            question_manager.edit(
                manager_actor,
                question_id,
                QuestionUpdate(title="Rejected edit"),
                status=ResourceStatus.PUBLISHED,
            )
    assert (
        await capture_state(question_manager, db_session, manager_actor, question_id)
        == before
    )
    question_manager.edit(
        manager_actor, question_id, QuestionUpdate(title="Recovered edit")
    )
    with Session(db_session.get_bind()) as persisted:
        saved = persisted.get(Question, question_id)
        assert saved is not None
        assert saved.title == "Recovered edit"


@pytest.mark.asyncio
async def test_partial_initial_upload_rolls_back_question_and_written_files(
    question_manager: QuestionManager,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
) -> None:
    """An upload failure during creation cleans new files and both database rows."""
    original_write = question_manager.storage.storage.write
    failed_id: UUID | None = None
    attempted_paths: list[str] = []

    def fail_second_write(path: str, data: Any) -> str:
        """Write the first file and fail the second after recording pending state."""
        nonlocal failed_id
        failed_id = db_session.exec(select(Question)).one().id
        attempted_paths.append(path)
        if path.endswith("second.txt"):
            raise OSError("simulated partial upload failure")
        return original_write(path, data)

    with monkeypatch.context() as patch:
        patch.setattr(question_manager.storage.storage, "write", fail_second_write)
        with pytest.raises(FileSaveError, match="simulated partial upload failure"):
            await question_manager.create_with_files(
                manager_actor,
                make_question_payload().question,
                [
                    FilePayload(filename="first.txt", content="first"),
                    FilePayload(filename="second.txt", content="second"),
                ],
            )
    assert failed_id is not None
    assert len(attempted_paths) == 2
    assert all(
        not question_manager.storage.storage.exists(path) for path in attempted_paths
    )
    with Session(db_session.get_bind()) as persisted:
        assert persisted.get(Resource, failed_id) is None
        assert persisted.get(Question, failed_id) is None
    resource, _ = question_manager.create(
        manager_actor, make_question_payload(title="After upload failure").question
    )
    with Session(db_session.get_bind()) as persisted:
        assert persisted.get(Resource, resource.id) is not None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "first_filename", ["first.txt", "notes.txt"], ids=["new-file", "overwrite-existing"]
)
async def test_partial_upload_preserves_previously_committed_question_and_files(
    question_manager: QuestionManager,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    manager_actor: DeveloperProfile,
    managed_question: tuple[Resource, Question],
    first_filename: str,
) -> None:
    """A later failed upload removes its new files while preserving earlier work."""
    _, question = managed_question
    question_id = question.id
    before = await capture_state(
        question_manager, db_session, manager_actor, question_id
    )
    original_write = question_manager.storage.storage.write

    def fail_second_write(path: str, data: Any) -> str:
        """Simulate a partial batch failure without altering existing filenames."""
        if path.endswith("second.txt"):
            raise OSError("simulated partial upload failure")
        return original_write(path, data)

    with monkeypatch.context() as patch:
        patch.setattr(question_manager.storage.storage, "write", fail_second_write)
        with pytest.raises(FileSaveError, match="simulated partial upload failure"):
            await question_manager.upload_files(
                manager_actor,
                question_id,
                [
                    FilePayload(filename=first_filename, content="first"),
                    FilePayload(filename="second.txt", content="second"),
                ],
            )
    assert (
        await capture_state(question_manager, db_session, manager_actor, question_id)
        == before
    )
    await question_manager.write_file(manager_actor, question_id, "retry.txt", "retry")
    assert (
        await question_manager.read_file(manager_actor, question_id, "retry.txt")
        == b"retry"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["snapshot", "delete-after-removal"])
async def test_delete_storage_failure_preserves_records_and_original_files(
    question_manager: QuestionManager,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    manager_actor: DeveloperProfile,
    managed_question: tuple[Resource, Question],
    failure: str,
) -> None:
    """Failed deletion retains committed records and restores removed files."""
    _, question = managed_question
    question_id = question.id
    before = await capture_state(
        question_manager, db_session, manager_actor, question_id
    )
    original_delete = question_manager.storage.delete_directory

    def fail_storage(path: str) -> None:
        """Fail before deletion or after removing files to exercise recovery."""
        if failure == "delete-after-removal":
            original_delete(path)
        raise StorageOperationError(
            "delete question", path, "simulated storage failure"
        )

    with monkeypatch.context() as patch:
        method = "snapshot_directory" if failure == "snapshot" else "delete_directory"
        patch.setattr(question_manager.storage, method, fail_storage)
        with pytest.raises(StorageOperationError, match="simulated storage failure"):
            question_manager.delete(manager_actor, question_id)
    assert (
        await capture_state(question_manager, db_session, manager_actor, question_id)
        == before
    )
    question_manager.edit(
        manager_actor, question_id, QuestionUpdate(title="Still editable")
    )


@pytest.mark.asyncio
async def test_create_rolls_back_record_and_files_when_commit_fails(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    question_manager: QuestionManager,
    question_repository: QuestionRepository,
    make_question_payload: MakeQuestionPayload,
    manager_actor: DeveloperProfile,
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
                manager_actor, payload.question, payload.files or []
            )

    assert staged_question is not None
    question_id, question_file = staged_question
    assert question_repository.get(question_id) is None
    assert not question_manager.storage.storage.exists(question_file)


@pytest.mark.asyncio
async def test_delete_restores_files_when_commit_fails(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    question_manager: QuestionManager,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
) -> None:
    payload = make_question_payload()
    resource, question = await question_manager.create_with_files(
        manager_actor, payload.question, payload.files or []
    )
    resource_id = resource.id
    path = question.storage_path
    before = await capture_state(
        question_manager, db_session, manager_actor, resource_id
    )

    def fail_commit() -> None:
        assert not question_manager.storage.storage.exists(path)
        raise RuntimeError("commit failed")

    with monkeypatch.context() as patch:
        patch.setattr(db_session, "commit", fail_commit)
        with pytest.raises(RuntimeError, match="commit failed"):
            question_manager.delete(manager_actor, resource_id)

    assert db_session.get(Resource, resource_id) is not None
    assert question_manager.get(manager_actor, resource_id)[1].id == resource_id
    assert (
        await question_manager.read_file(manager_actor, resource_id, "question.html")
        == b"<p>Question</p>"
    )
    assert (
        await capture_state(question_manager, db_session, manager_actor, resource_id)
        == before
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
