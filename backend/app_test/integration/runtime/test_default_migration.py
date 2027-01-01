"""Exercise the runtime default backfill on the test database."""

from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlmodel import Session, select

from app_test.factories.question_factory import MakeQuestion
from backend.runtime import RuntimeLanguage
from backend.runtime.models import QuestionRuntime


def test_backfill_missing_runtime_defaults(
    db_session: Session, make_question: MakeQuestion
) -> None:
    """Fill missing defaults once and preserve existing and disabled rows."""
    scripts = ScriptDirectory(str(Path(__file__).resolve().parents[3] / "migrations"))
    revision = scripts.get_revision("afaab2b3f753")
    assert revision is not None
    expected = set()
    for py, js, default, chosen in [
        (True, True, None, "javascript"),
        (True, True, "python", "python"),
        (True, True, "javascript", "javascript"),
        (True, False, None, "python"),
        (False, True, None, "javascript"),
        (True, None, None, "python"),
        (None, True, None, "javascript"),
        (False, False, None, None),
        (None, None, None, None),
    ]:
        question = make_question(isAdaptive=True)
        for language, enabled, entry in [
            ("python", py, "server.py"),
            ("javascript", js, "server.js"),
        ]:
            if enabled is None:
                continue
            runtime = QuestionRuntime(
                question_id=question.id,
                language=RuntimeLanguage(language),
                enabled=enabled,
                entry=entry,
                is_default=language == default,
            )
            db_session.add(runtime)
            if language == chosen:
                expected.add(runtime.id)
    db_session.flush()
    context = MigrationContext.configure(db_session.connection())
    with Operations.context(context):
        for _ in range(2):
            revision.module.upgrade()
            actual = db_session.exec(
                select(QuestionRuntime.id).where(QuestionRuntime.is_default)
            )
            assert set(actual) == expected
