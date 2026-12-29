"""Exercise the public question-manager interface and inspect committed state."""

from collections.abc import Generator
from contextlib import contextmanager
from pathlib import PurePosixPath
from typing import Any, NoReturn
from uuid import UUID

import pytest
from sqlmodel import Session

from backend.developer.model import DeveloperProfile
from backend.question import Question, QuestionUpdate
from backend.question.manager import QuestionManager
from backend.resources import AccessLevel, Resource
from backend.storage import FilePayload

READ_OPERATIONS = ("get", "list_files", "read_all_files", "read_file")
OPERATIONS = (
    *READ_OPERATIONS,
    "edit",
    "delete",
    "write_file",
    "delete_file",
    "rename_file",
    "upload_files",
)
ALLOWED_OPERATIONS = {
    None: (),
    AccessLevel.VIEW: READ_OPERATIONS,
    AccessLevel.EDIT: tuple(
        operation for operation in OPERATIONS if operation != "delete"
    ),
    AccessLevel.FULL: OPERATIONS,
    AccessLevel.OWNER: OPERATIONS,
}
INITIAL_FILES = {"question.html": "<p>Question</p>", "notes.txt": "notes"}


@contextmanager
def forbid_storage_access(
    manager: QuestionManager, monkeypatch: pytest.MonkeyPatch
) -> Generator[None]:
    """Fail if authorization-denied operations reach any question storage method."""

    def forbidden(*_args: Any, **_kwargs: Any) -> NoReturn:
        """Make unexpected storage access fail independently of the expected error."""
        raise AssertionError("Authorization must happen before storage access")

    with monkeypatch.context() as patch:
        for method in (
            "list_file_paths",
            "load_files",
            "read_file_bytes",
            "write_file",
            "delete_file",
            "rename_file",
            "save_files",
            "snapshot_directory",
            "delete_directory",
        ):
            patch.setattr(manager.storage, method, forbidden)
        yield


async def run_operation(
    manager: QuestionManager,
    operation: str,
    actor: DeveloperProfile | None,
    question_id: UUID,
) -> object:
    """Call a manager operation using the current sync or async interface."""
    if operation == "get":
        return manager.get_details(actor, question_id)
    if operation == "edit":
        return manager.edit(
            actor, question_id, QuestionUpdate(title="Updated shared question")
        )
    if operation == "delete":
        return manager.delete(actor, question_id)
    if operation == "list_files":
        return await manager.list_files(actor, question_id)
    if operation == "read_all_files":
        return await manager.read_all_files(actor, question_id)
    if operation == "read_file":
        return await manager.read_file(actor, question_id, "question.html")
    if operation == "write_file":
        return await manager.write_file(actor, question_id, "extra.txt", "extra")
    if operation == "delete_file":
        return await manager.delete_file(actor, question_id, "notes.txt")
    if operation == "rename_file":
        return await manager.rename_file(actor, question_id, "notes.txt", "renamed.txt")
    if operation == "upload_files":
        return await manager.upload_files(
            actor, question_id, [FilePayload(filename="extra.txt", content="extra")]
        )
    raise ValueError(f"Unknown manager operation: {operation}")


async def capture_state(
    manager: QuestionManager,
    session: Session,
    owner: DeveloperProfile,
    question_id: UUID,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Read committed database values and file contents independently."""
    with Session(session.get_bind()) as persisted:
        resource = persisted.get(Resource, question_id)
        question = persisted.get(Question, question_id)
        assert resource is not None
        assert question is not None
        values = resource.model_dump(), question.model_dump()
    files = await manager.read_all_files(owner, question_id)
    return *values, {file.filename: file.content for file in files}


async def assert_success(
    manager: QuestionManager,
    session: Session,
    owner: DeveloperProfile,
    question_id: UUID,
    storage_path: str,
    operation: str,
    result: object,
) -> None:
    """Verify a permitted operation produces its observable result."""
    if operation == "delete":
        assert result is None
        with Session(session.get_bind()) as persisted:
            assert persisted.get(Resource, question_id) is None
            assert persisted.get(Question, question_id) is None
        assert not manager.storage.storage.exists(storage_path)
        return

    resource, question, files = await capture_state(
        manager, session, owner, question_id
    )
    assert resource["owner_id"] == owner.id
    assert question["title"] == (
        "Updated shared question" if operation == "edit" else "Managed question"
    )
    expected_files = dict(INITIAL_FILES)
    if operation in {"write_file", "upload_files"}:
        expected_files["extra.txt"] = "extra"
    elif operation == "delete_file":
        del expected_files["notes.txt"]
    elif operation == "rename_file":
        expected_files["renamed.txt"] = expected_files.pop("notes.txt")
    assert files == expected_files

    if operation == "get":
        assert isinstance(result, tuple)
        assert result[0].id == result[1].id == question_id
    elif operation == "read_file":
        assert result == b"<p>Question</p>"
    elif operation == "list_files":
        assert {PurePosixPath(path).name for path in result} == set(INITIAL_FILES)
    elif operation == "read_all_files":
        assert {file.filename: file.content for file in result} == INITIAL_FILES
