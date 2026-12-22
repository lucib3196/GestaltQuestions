"""Verify rendering against real question persistence and local files."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from app_test.factories.question_factory import MakeQuestion
from backend.question.repository import QuestionRepository
from backend.question.storage import QuestionStorage
from backend.resources import Resource, ResourceStatus, ResourceType
from backend.runtime.model import QuestionInstance, QuestionRunTime, RuntimeLanguage
from backend.runtime.parser import TemplateParser, TemplateParserConfig
from backend.runtime.repository import QuestionRuntimeRepository
from backend.runtime.service.runtime import QuestionRunner
from backend.sandbox_client import SandboxClient
from backend.storage import LocalStorage

pytestmark = pytest.mark.asyncio


@pytest.mark.parametrize("adaptive", [False, True], ids=["static", "adaptive"])
async def test_runner_uses_saved_metadata_and_files_without_committing_or_saving_instances(
    db_session: Session,
    test_engine: Engine,
    make_question: MakeQuestion,
    tmp_path: Path,
    adaptive: bool,
) -> None:
    """Render a file snapshot while leaving database transaction ownership to callers."""
    directory = tmp_path / "question"
    directory.mkdir()
    template = "<p>{{params.value}}</p>"
    (directory / "question.html").write_text(template)
    question = make_question(
        isAdaptive=adaptive,
        storage_type="local",
        storage_path=str(directory),
        status=ResourceStatus.PUBLISHED,
    )
    if adaptive:
        (directory / "server.py").write_text(
            "def generate(): return {'params': {'value': 8}}"
        )
        db_session.add(
            QuestionRunTime(
                question_id=question.id,
                language=RuntimeLanguage.PYTHON,
                entry="server.py",
                is_default=True,
            )
        )
        db_session.commit()

    pending = Resource(type=ResourceType.QUESTION, status=ResourceStatus.DRAFT)
    db_session.add(pending)
    questions = QuestionRepository(db_session)
    client = MagicMock(spec=SandboxClient)
    client.execute.return_value = {"output": {"params": {"value": 8}}, "logs": ["done"]}
    runner = QuestionRunner(
        questions=questions,
        storage=QuestionStorage(LocalStorage(), questions),
        runtimes=QuestionRuntimeRepository(db_session),
        client=client,
        parser=TemplateParser(
            TemplateParserConfig(stringify=lambda value: f"generated={value}")
        ),
    )

    prepared = await runner.prepare(question.id)
    (directory / "question.html").write_text("New template after preparation")
    result = await runner.execute(prepared)

    assert result.qmeta.id == question.id
    assert result.qmeta.topics == ["math"]
    assert result.solution_html is None
    if adaptive:
        assert result.question_html == "<p>generated=8</p>"
        assert result.quiz_data == {"params": {"value": 8}}
        assert result.logs == ["done"]
        client.execute.assert_awaited_once()
        assert client.execute.call_args.args[0]["files"]["question.html"] == template
    else:
        assert result.question_html == template
        client.execute.assert_not_awaited()

    assert db_session.exec(select(QuestionInstance)).all() == []
    assert len(db_session.exec(select(QuestionRunTime)).all()) == int(adaptive)
    with Session(test_engine) as observer:
        assert observer.get(Resource, pending.id) is None
        assert observer.exec(select(QuestionInstance)).all() == []
