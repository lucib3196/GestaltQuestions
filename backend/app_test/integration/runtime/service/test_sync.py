from uuid import UUID

import pytest
from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from app_test.factories.question_factory import MakeQuestion
from backend.runtime import (
    RuntimeConfig,
    RuntimeConfigSource,
    RuntimeLanguage,
    RuntimeSync,
)
from backend.runtime.exceptions import (
    ConfigurationError,
    InvalidEntryError,
    InvalidFilePayloadError,
)
from backend.runtime.models import QuestionRuntime
from backend.runtime.repository import QuestionRuntimeRepository


@pytest.fixture
def question_id(make_question: MakeQuestion) -> UUID:
    """Create a persisted adaptive question."""
    return make_question(isAdaptive=True).id


@pytest.fixture
def runtime_sync(db_session: Session) -> RuntimeSync:
    """Compose the real discovery, repository, and sync implementation."""
    return RuntimeSync(
        session=db_session,
        runtimes=QuestionRuntimeRepository(db_session),
    )


def _question_files(*entries: str) -> list[str]:
    """Return filenames for a question with the supplied entries."""
    return ["question.html", *entries]


def _stored_runtimes(
    engine: Engine,
    question_id: UUID,
) -> dict[RuntimeLanguage, QuestionRuntime]:
    """Read committed rows through an independent session."""
    with Session(engine) as observer:
        rows = observer.exec(
            select(QuestionRuntime).where(QuestionRuntime.question_id == question_id)
        ).all()
        return {row.language: row for row in rows}


@pytest.mark.parametrize(
    ("entry", "language"),
    [
        ("server.py", RuntimeLanguage.PYTHON),
        ("server.js", RuntimeLanguage.JAVASCRIPT),
    ],
)
def test_caller_commits_inferred_runtime(
    db_session: Session,
    runtime_sync: RuntimeSync,
    test_engine: Engine,
    question_id: UUID,
    entry: str,
    language: RuntimeLanguage,
) -> None:
    """Persist an inferred runtime that another session can read."""
    returned = runtime_sync.sync_from_filenames(
        question_id,
        _question_files(entry),
    )
    db_session.commit()

    stored = _stored_runtimes(test_engine, question_id)

    assert set(stored) == {language}
    assert stored[language].id == returned[0].id
    assert stored[language].entry == entry
    assert stored[language].func_name == "generate"
    assert stored[language].source == RuntimeConfigSource.INFERRED
    assert stored[language].enabled is True
    assert stored[language].is_default is True


def test_repeated_sync_preserves_runtime_identity(
    db_session: Session,
    runtime_sync: RuntimeSync,
    test_engine: Engine,
    question_id: UUID,
) -> None:
    """Repeated synchronization reuses the existing configuration row."""
    files = _question_files("server.py")

    runtime_sync.sync_from_filenames(question_id, files)
    db_session.commit()
    original_id = _stored_runtimes(test_engine, question_id)[RuntimeLanguage.PYTHON].id

    runtime_sync.sync_from_filenames(question_id, files)
    db_session.commit()

    stored = _stored_runtimes(test_engine, question_id)
    assert set(stored) == {RuntimeLanguage.PYTHON}
    assert stored[RuntimeLanguage.PYTHON].id == original_id


def test_sync_updates_configuration_in_place(
    db_session: Session,
    runtime_sync: RuntimeSync,
    test_engine: Engine,
    question_id: UUID,
) -> None:
    """Explicit configuration updates the existing language's row."""
    runtime_sync.sync_from_filenames(
        question_id,
        _question_files("server.py"),
    )
    db_session.commit()
    original_id = _stored_runtimes(test_engine, question_id)[RuntimeLanguage.PYTHON].id

    runtime_sync.replace_configurations(
        question_id,
        [
            RuntimeConfig(
                language=RuntimeLanguage.PYTHON,
                entry="server2.py",
                func_name="build_question",
            )
        ],
        _question_files("server2.py"),
    )
    db_session.commit()

    stored = _stored_runtimes(test_engine, question_id)
    assert set(stored) == {RuntimeLanguage.PYTHON}

    runtime = stored[RuntimeLanguage.PYTHON]
    assert runtime.id == original_id
    assert runtime.entry == "server2.py"
    assert runtime.func_name == "build_question"
    assert runtime.source == RuntimeConfigSource.MANUAL


@pytest.mark.parametrize(
    "replacement_entry",
    [None, "server.js"],
    ids=["remove-generator", "replace-with-javascript"],
)
def test_sync_removes_obsolete_file_derived_runtime(
    db_session: Session,
    runtime_sync: RuntimeSync,
    test_engine: Engine,
    question_id: UUID,
    replacement_entry: str | None,
) -> None:
    """Remove configurations whose entry is no longer in the package."""
    runtime_sync.sync_from_filenames(
        question_id,
        _question_files("server.py"),
    )
    db_session.commit()
    entries = () if replacement_entry is None else (replacement_entry,)

    runtime_sync.sync_from_filenames(
        question_id,
        _question_files(*entries),
    )
    db_session.commit()

    stored = _stored_runtimes(test_engine, question_id)
    if replacement_entry is None:
        assert stored == {}
    else:
        assert set(stored) == {RuntimeLanguage.JAVASCRIPT}
        assert stored[RuntimeLanguage.JAVASCRIPT].is_default is True


@pytest.mark.parametrize(
    "source", [RuntimeConfigSource.MANUAL, RuntimeConfigSource.CONFIG_FILE]
)
@pytest.mark.parametrize("enabled", [True, False])
@pytest.mark.parametrize("overwrite_manual", [False, True])
def test_sync_respects_manual_configuration_policy(
    runtime_sync: RuntimeSync,
    db_session: Session,
    test_engine: Engine,
    question_id: UUID,
    source: RuntimeConfigSource,
    enabled: bool,
    overwrite_manual: bool,
) -> None:
    """Preserve manual settings unless replacement is explicitly requested."""
    manual = QuestionRuntime(
        question_id=question_id,
        language=RuntimeLanguage.PYTHON,
        entry="custom.py",
        func_name="build_question",
        source=source,
        enabled=enabled,
        is_default=enabled,
    )
    db_session.add(manual)
    db_session.commit()
    original_id = manual.id

    runtime_sync.sync_from_filenames(
        question_id,
        _question_files("server.py", "custom.py"),
        overwrite_manual=overwrite_manual,
    )
    db_session.commit()

    stored = _stored_runtimes(test_engine, question_id)
    assert set(stored) == {RuntimeLanguage.PYTHON}
    runtime = stored[RuntimeLanguage.PYTHON]
    assert runtime.id == original_id

    if overwrite_manual:
        assert runtime.entry == "server.py"
        assert runtime.func_name == "generate"
        assert runtime.source == RuntimeConfigSource.INFERRED
        assert runtime.enabled is True
        assert runtime.is_default is True
    else:
        assert runtime.entry == "custom.py"
        assert runtime.func_name == "build_question"
        assert runtime.source == RuntimeConfigSource.MANUAL
        assert runtime.enabled is enabled
        assert runtime.is_default is enabled


def test_sync_preserves_manual_default_over_discovered_default(
    runtime_sync: RuntimeSync,
    db_session: Session,
    test_engine: Engine,
    question_id: UUID,
) -> None:
    """A preserved manual default takes precedence over inference."""
    db_session.add(
        QuestionRuntime(
            question_id=question_id,
            language=RuntimeLanguage.PYTHON,
            entry="custom.py",
            source=RuntimeConfigSource.MANUAL,
            is_default=True,
        )
    )
    db_session.commit()

    runtime_sync.sync_from_filenames(
        question_id,
        _question_files("custom.py", "server.js"),
    )
    db_session.commit()

    stored = _stored_runtimes(test_engine, question_id)
    assert set(stored) == {
        RuntimeLanguage.PYTHON,
        RuntimeLanguage.JAVASCRIPT,
    }
    assert stored[RuntimeLanguage.PYTHON].is_default is True
    assert stored[RuntimeLanguage.JAVASCRIPT].is_default is False


@pytest.mark.parametrize(
    ("old_default", "new_default"),
    [
        (RuntimeLanguage.PYTHON, RuntimeLanguage.JAVASCRIPT),
        (RuntimeLanguage.JAVASCRIPT, RuntimeLanguage.PYTHON),
    ],
)
def test_sync_switches_default_between_existing_rows(
    runtime_sync: RuntimeSync,
    db_session: Session,
    test_engine: Engine,
    question_id: UUID,
    old_default: RuntimeLanguage,
    new_default: RuntimeLanguage,
) -> None:
    """Transfer the default without violating the unique-default index."""
    entries = {
        RuntimeLanguage.PYTHON: "server.py",
        RuntimeLanguage.JAVASCRIPT: "server.js",
    }
    for language, entry in entries.items():
        db_session.add(
            QuestionRuntime(
                # Put the new default first in primary-key order so the
                # test exercises the need to clear the old default first.
                id=UUID(int=1 if language == new_default else 2),
                question_id=question_id,
                language=language,
                entry=entry,
                source=RuntimeConfigSource.CONFIG_FILE,
                is_default=language == old_default,
            )
        )
    db_session.commit()
    original = _stored_runtimes(test_engine, question_id)

    runtime_sync.replace_configurations(
        question_id,
        [
            RuntimeConfig(
                language=language,
                entry=entry,
                is_default=language == new_default,
            )
            for language, entry in entries.items()
        ],
        _question_files(*entries.values()),
    )
    db_session.commit()

    stored = _stored_runtimes(test_engine, question_id)
    assert {language: runtime.id for language, runtime in stored.items()} == {
        language: runtime.id for language, runtime in original.items()
    }
    assert stored[new_default].is_default is True
    assert stored[old_default].is_default is False


def test_caller_rolls_back_when_commit_fails(
    runtime_sync: RuntimeSync,
    db_session: Session,
    test_engine: Engine,
    question_id: UUID,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Restore the previous runtime and default after flushed writes fail."""
    runtime_sync.sync_from_filenames(
        question_id,
        _question_files("server.py"),
    )
    db_session.commit()
    original_id = _stored_runtimes(test_engine, question_id)[RuntimeLanguage.PYTHON].id

    def fail_commit() -> None:
        """Fail after verifying that replacement writes reached the session."""
        pending = db_session.exec(
            select(QuestionRuntime).where(QuestionRuntime.question_id == question_id)
        ).all()
        assert len(pending) == 1
        assert pending[0].language == RuntimeLanguage.JAVASCRIPT
        assert pending[0].is_default is True
        raise RuntimeError("commit failed")

    with monkeypatch.context() as patch:
        patch.setattr(db_session, "commit", fail_commit)
        with pytest.raises(RuntimeError, match="commit failed"):
            runtime_sync.sync_from_filenames(
                question_id,
                _question_files("server.js"),
            )
            db_session.commit()

    db_session.rollback()
    stored = _stored_runtimes(test_engine, question_id)
    assert set(stored) == {RuntimeLanguage.PYTHON}
    assert stored[RuntimeLanguage.PYTHON].id == original_id
    assert stored[RuntimeLanguage.PYTHON].is_default is True

    # Rollback also leaves the original session usable.
    restored = db_session.exec(
        select(QuestionRuntime).where(QuestionRuntime.question_id == question_id)
    ).one()
    assert restored.id == original_id


@pytest.mark.parametrize("entry", ["server.py", "server.js"])
def test_sync_preserves_inferred_default(
    db_session: Session,
    runtime_sync: RuntimeSync,
    question_id: UUID,
    test_engine: Engine,
    entry: str,
) -> None:
    """Adding another language keeps the previously selected generator."""
    runtime_sync.sync_from_filenames(question_id, [entry])
    db_session.commit()
    runtime_sync.sync_from_filenames(question_id, ["server.py", "server.js"])
    db_session.commit()
    stored = _stored_runtimes(test_engine, question_id)
    assert len(stored) == 2
    assert [row.entry for row in stored.values() if row.is_default] == [entry]


@pytest.mark.parametrize(
    "entries", [["server.py", "server.js"], ["server.js", "server.py"]]
)
def test_sync_defaults_to_javascript(
    runtime_sync: RuntimeSync, question_id: UUID, entries: list[str]
) -> None:
    """Prefer JavaScript when both generators are first discovered."""
    rows = runtime_sync.sync_from_filenames(question_id, entries)
    assert len(rows) == 2
    assert [row.entry for row in rows if row.is_default] == ["server.js"]


def test_manual_rejects_duplicate_names(
    runtime_sync: RuntimeSync, question_id: UUID
) -> None:
    """Manual configuration also validates filename uniqueness."""
    with pytest.raises(InvalidFilePayloadError, match="duplicate filenames"):
        runtime_sync.replace_configurations(question_id, [], ["server.py", "server.py"])


@pytest.mark.parametrize(
    ("runtimes", "error_type", "message"),
    [
        (
            [
                {"language": "python", "entry": "server.py"},
                {"language": "python", "entry": "another.py"},
            ],
            ConfigurationError,
            "at most one runtime per language",
        ),
        (
            [
                {
                    "language": "python",
                    "entry": "server.py",
                    "is_default": True,
                },
                {
                    "language": "javascript",
                    "entry": "server.js",
                    "is_default": True,
                },
            ],
            ConfigurationError,
            "at most one enabled default",
        ),
        (
            [{"language": "python", "entry": "missing.py"}],
            InvalidEntryError,
            "missing.py",
        ),
        (
            [{"language": "python", "entry": "server.js"}],
            InvalidEntryError,
            "extension",
        ),
        (
            [
                {
                    "language": "python",
                    "entry": "server.py",
                    "func_name": " ",
                },
            ],
            ConfigurationError,
            "function name",
        ),
    ],
    ids=[
        "duplicate-language",
        "multiple-defaults",
        "missing-entry",
        "wrong-extension",
        "blank-function",
    ],
)
def test_manual_rejects_invalid_runtime_definitions(
    runtime_sync: RuntimeSync,
    question_id: UUID,
    runtimes: list[dict[str, object]],
    error_type: type[Exception],
    message: str,
) -> None:
    """Validate user-supplied definitions before storing them."""
    definitions = [RuntimeConfig.model_validate(row) for row in runtimes]
    with pytest.raises(error_type, match=message):
        runtime_sync.replace_configurations(
            question_id, definitions, ["server.py", "server.js"]
        )
