"""Verify runtime metadata and files together through the manager interface."""

from uuid import UUID

import pytest
import pytest_asyncio
from sqlmodel import Session

from app_test.factories.question_factory import MakeQuestionPayload
from backend.developer.model import DeveloperProfile
from backend.question import QuestionUpdate
from backend.question.manager import QuestionManager
from backend.runtime import (
    InvalidEntryError,
    RuntimeConfig,
    RuntimeConfigSource,
    RuntimeLanguage,
)
from backend.runtime.models import QuestionRuntime
from backend.runtime.repository import QuestionRuntimeRepository
from backend.storage import FilePayload

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def adaptive_id(
    question_manager: QuestionManager,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
) -> UUID:
    """Create a committed question with one conventional generator."""
    resource, _ = await question_manager.create_with_files(
        manager_actor,
        make_question_payload(isAdaptive=True).question,
        [
            FilePayload(filename="server.py", content="original"),
            FilePayload(filename="question.html", content="question"),
        ],
    )
    return resource.id


def saved(session: Session, question_id: UUID) -> dict[str, QuestionRuntime]:
    """Inspect committed settings through a fresh session."""
    with Session(session.get_bind()) as observer:
        rows = QuestionRuntimeRepository(observer).list_for_question(
            question_id, include_disabled=True
        )
        return {row.entry: row for row in rows}


async def test_rename_requires_explicit_custom_configuration(
    question_manager: QuestionManager,
    manager_actor: DeveloperProfile,
    adaptive_id: UUID,
    db_session: Session,
) -> None:
    """Drop an inferred entry on rename and refuse to invalidate a manual one."""
    assert saved(db_session, adaptive_id)["server.py"].is_default
    await question_manager.rename_file(
        manager_actor, adaptive_id, "server.py", "custom.py"
    )
    assert saved(db_session, adaptive_id) == {}
    await question_manager.configure_runtime(
        manager_actor,
        adaptive_id,
        RuntimeConfig(language=RuntimeLanguage.PYTHON, entry="custom.py"),
    )
    with pytest.raises(InvalidEntryError):
        await question_manager.rename_file(
            manager_actor, adaptive_id, "custom.py", "other.py"
        )
    with pytest.raises(InvalidEntryError):
        await question_manager.delete_file(manager_actor, adaptive_id, "custom.py")
    assert (
        await question_manager.read_file(manager_actor, adaptive_id, "custom.py")
        == b"original"
    )
    assert (
        saved(db_session, adaptive_id)["custom.py"].source == RuntimeConfigSource.MANUAL
    )
    await question_manager.write_file(manager_actor, adaptive_id, "server.py", "new")
    await question_manager.reset_runtime(
        manager_actor, adaptive_id, RuntimeLanguage.PYTHON
    )
    assert (
        saved(db_session, adaptive_id)["server.py"].source
        == RuntimeConfigSource.INFERRED
    )


async def test_upload_default_and_delete(
    question_manager: QuestionManager,
    manager_actor: DeveloperProfile,
    adaptive_id: UUID,
    db_session: Session,
) -> None:
    """Keep defaults and sources across batch upload, selection and removal."""
    await question_manager.upload_files(
        manager_actor,
        adaptive_id,
        [
            FilePayload(filename="server.js", content="javascript"),
            FilePayload(filename="other.py", content="helper"),
        ],
    )
    assert saved(db_session, adaptive_id)["server.py"].is_default
    question_manager.set_default_runtime(
        manager_actor, adaptive_id, RuntimeLanguage.JAVASCRIPT
    )
    rows = saved(db_session, adaptive_id)
    assert rows["server.js"].is_default
    assert all(row.source == RuntimeConfigSource.INFERRED for row in rows.values())
    await question_manager.delete_file(manager_actor, adaptive_id, "server.js")
    rows = saved(db_session, adaptive_id)
    assert set(rows) == {"server.py"}
    assert rows["server.py"].is_default


async def test_discover_existing_files_when_becoming_adaptive(
    question_manager: QuestionManager,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
    db_session: Session,
) -> None:
    """Discover files from a static question when adaptation is enabled."""
    resource, _ = question_manager.create(
        manager_actor, make_question_payload(isAdaptive=False).question
    )
    question_id = resource.id
    await question_manager.write_file(
        manager_actor, question_id, "server.py", "original"
    )
    assert not saved(db_session, question_id)
    question_manager.edit(manager_actor, question_id, QuestionUpdate(isAdaptive=True))
    assert saved(db_session, question_id)["server.py"].is_default


@pytest.mark.parametrize("operation", ["write", "rename", "delete", "upload"])
async def test_commit_failure_restores_files_and_runtime(
    question_manager: QuestionManager,
    manager_actor: DeveloperProfile,
    adaptive_id: UUID,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    operation: str,
) -> None:
    """Recover the original generator and its row even after an overwrite."""
    original_id = saved(db_session, adaptive_id)["server.py"].id

    def fail_commit() -> None:
        raise RuntimeError("commit failed")

    with monkeypatch.context() as patch:
        patch.setattr(db_session, "commit", fail_commit)
        with pytest.raises(RuntimeError, match="commit failed"):
            if operation == "rename":
                await question_manager.rename_file(
                    manager_actor, adaptive_id, "server.py", "question.html"
                )
            elif operation == "delete":
                await question_manager.delete_file(
                    manager_actor, adaptive_id, "server.py"
                )
            elif operation == "write":
                await question_manager.write_file(
                    manager_actor, adaptive_id, "server.js", "new"
                )
            else:
                await question_manager.upload_files(
                    manager_actor,
                    adaptive_id,
                    [
                        FilePayload(filename="server.py", content="replacement"),
                        FilePayload(filename="server.js", content="new"),
                    ],
                )
    rows = saved(db_session, adaptive_id)
    assert set(rows) == {"server.py"}
    assert rows["server.py"].id == original_id
    files = await question_manager.read_all_files(manager_actor, adaptive_id)
    assert {f.filename: f.content for f in files} == {
        "server.py": "original",
        "question.html": "question",
    }


async def test_first_write_discovers_generator_and_edit_preserves_settings(
    question_manager: QuestionManager,
    manager_actor: DeveloperProfile,
    make_question_payload: MakeQuestionPayload,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Support a first upload without a directory and skip sync on content edits."""
    resource, _ = question_manager.create(
        manager_actor, make_question_payload(isAdaptive=True).question
    )
    question_id = resource.id
    await question_manager.write_file(manager_actor, question_id, "server.py", "first")
    assert saved(db_session, question_id)["server.py"].is_default

    def unexpected_commit() -> None:
        """Catch an unnecessary transaction during autosave."""
        pytest.fail("Content edits should not commit runtime changes")

    monkeypatch.setattr(db_session, "commit", unexpected_commit)
    await question_manager.write_file(manager_actor, question_id, "server.py", "second")
    assert (
        await question_manager.read_file(manager_actor, question_id, "server.py")
        == b"second"
    )
