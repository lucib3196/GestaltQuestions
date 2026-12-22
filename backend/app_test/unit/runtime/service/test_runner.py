"""Exercise question preparation and execution through the runner interface."""

from dataclasses import dataclass
from unittest.mock import MagicMock, Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from backend.question.exceptions import QuestionNotFound
from backend.question.models import QuestionRead
from backend.question.repository import QuestionRepository
from backend.question.storage import QuestionStorage
from backend.resources import ResourceStatus
from backend.runtime import (
    PreparedAdaptiveQuestion,
    PreparedStaticQuestion,
    QuestionRunner,
    RuntimeConfigRead,
    RuntimeConfigSource,
    RuntimeEntryPoint,
    RuntimeLanguage,
    TemplateRenderer,
    TemplateRendererConfig,
)
from backend.runtime.exceptions import (
    ConfigurationError,
    InvalidEntryError,
    MissingQuestionFileError,
    MissingRuntimeOutputError,
    RuntimeExecutionError,
    RuntimeResolutionError,
)
from backend.runtime.repository import QuestionRuntimeRepository
from backend.sandbox_client import SandboxClient
from backend.storage import FilePayload

pytestmark = pytest.mark.asyncio


@dataclass
class RunnerSetup:
    """Expose a runner and its isolated dependencies for each scenario."""

    runner: QuestionRunner
    question: QuestionRead
    runtime: RuntimeConfigRead
    questions: MagicMock
    storage: MagicMock
    runtimes: MagicMock
    client: MagicMock
    renderer: Mock


@pytest.fixture
def setup() -> RunnerSetup:
    """Compose a runner with controlled persistence and a real configured renderer."""
    question = QuestionRead(
        id=uuid4(),
        title="Addition",
        storage_type="local",
        storage_path="questions/addition",
        status=ResourceStatus.PUBLISHED,
        isAdaptive=True,
        ai_generated=False,
    )
    runtime = RuntimeConfigRead(
        id=uuid4(),
        question_id=question.id,
        language=RuntimeLanguage.PYTHON,
        entry="server.py",
        is_default=True,
        source=RuntimeConfigSource.INFERRED,
    )
    questions = MagicMock(spec=QuestionRepository)
    questions.to_read.return_value = question
    storage = MagicMock(spec=QuestionStorage)
    storage.load_files.return_value = [
        FilePayload(filename="question.html", content="<p>{{params.value}}</p>"),
        FilePayload(filename="solution.html", content="{{correct_answers.result}}"),
        FilePayload(filename="server.py", content="def generate(): return {}"),
        FilePayload(filename="server.js", content="export function generate() {}"),
    ]
    runtimes = MagicMock(spec=QuestionRuntimeRepository)
    runtimes.get_default.return_value = runtime
    runtimes.get_for_language.return_value = runtime
    client = MagicMock(spec=SandboxClient)
    client.execute.return_value = {
        "output": {"params": {"value": 3}, "correct_answers": {"result": 7}},
        "logs": ["generated"],
    }
    renderer = Mock(
        wraps=TemplateRenderer(
            TemplateRendererConfig(stringify=lambda value: f"value={value}")
        )
    )
    return RunnerSetup(
        runner=QuestionRunner(questions, storage, runtimes, client, renderer),
        question=question,
        runtime=runtime,
        questions=questions,
        storage=storage,
        runtimes=runtimes,
        client=client,
        renderer=renderer,
    )


async def test_static_preparation_and_execution_skip_the_client(
    setup: RunnerSetup,
) -> None:
    """Return static templates verbatim without runtime lookup or execution."""
    setup.question.isAdaptive = False

    prepared = await setup.runner.prepare(setup.question.id)
    assert isinstance(prepared, PreparedStaticQuestion)
    result = await setup.runner.execute(prepared)

    assert result.qmeta == setup.question
    assert result.question_html == "<p>{{params.value}}</p>"
    assert result.solution_html == "{{correct_answers.result}}"
    assert result.logs == []
    assert result.quiz_data is None
    setup.runtimes.get_default.assert_not_awaited()
    setup.runtimes.get_for_language.assert_not_awaited()
    setup.client.execute.assert_not_awaited()
    setup.renderer.render.assert_not_called()


async def test_adaptive_preparation_contains_files_and_runtime_without_execution(
    setup: RunnerSetup,
) -> None:
    """Produce a serializable preparation that does not execute or save anything."""
    prepared = await setup.runner.prepare(setup.question.id)

    assert isinstance(prepared, PreparedAdaptiveQuestion)
    assert prepared.qmeta == setup.question
    assert prepared.runtime.entry == "server.py"
    assert prepared.runtime.func_name == "generate"
    assert prepared.runtime.files["server.py"] == "def generate(): return {}"
    assert PreparedAdaptiveQuestion.model_validate_json(
        prepared.model_dump_json()
    ).model_dump(mode="json") == prepared.model_dump(mode="json")
    setup.runtimes.get_default.assert_awaited_once_with(setup.question.id)
    setup.client.execute.assert_not_awaited()
    setup.questions.add.assert_not_called()
    setup.runtimes.add.assert_not_called()


async def test_explicit_language_selects_the_requested_runtime(
    setup: RunnerSetup,
) -> None:
    """Choose the requested language instead of the default runtime."""
    setup.runtimes.get_for_language.return_value = RuntimeConfigRead(
        id=uuid4(),
        question_id=setup.question.id,
        language=RuntimeLanguage.JAVASCRIPT,
        entry="server.js",
        func_name="build",
        source=RuntimeConfigSource.MANUAL,
    )

    result = await setup.runner.run(
        setup.question.id, selection=RuntimeLanguage.JAVASCRIPT
    )

    setup.runtimes.get_for_language.assert_awaited_once_with(
        setup.question.id, RuntimeLanguage.JAVASCRIPT
    )
    setup.runtimes.get_default.assert_not_awaited()
    payload = setup.client.execute.call_args.args[0]
    assert payload["language"] == "javascript"
    assert payload["entry"] == "server.js"
    assert payload["func_name"] == "build"
    assert result.question_html == "<p>value=3</p>"


async def test_execution_uses_only_prepared_data_and_the_injected_renderer(
    setup: RunnerSetup,
) -> None:
    """Render the prepared snapshot without reloading files or runtime settings."""
    prepared = await setup.runner.prepare(setup.question.id)
    setup.questions.to_read.side_effect = AssertionError("Unexpected metadata reload")
    setup.storage.load_files.side_effect = AssertionError("Unexpected file reload")
    setup.runtimes.get_default.side_effect = AssertionError("Unexpected runtime reload")
    setup.runtime.entry = "changed.py"

    result = await setup.runner.execute(prepared)

    assert result.question_html == "<p>value=3</p>"
    assert result.solution_html == "value=7"
    assert result.logs == ["generated"]
    quiz_data = result.model_dump()["quiz_data"]
    assert quiz_data["params"] == {"value": 3}
    assert quiz_data["correct_answers"] == {"result": 7}
    assert setup.client.execute.call_args.args[0]["entry"] == "server.py"
    assert setup.renderer.render.call_count == 2


async def test_prepared_question_can_generate_independent_results(
    setup: RunnerSetup,
) -> None:
    """Reuse a preparation without caching output or modifying its templates."""
    prepared = await setup.runner.prepare(setup.question.id)
    setup.client.execute.side_effect = [
        {"output": {"params": {"value": value}}} for value in (4, 9)
    ]

    first = await setup.runner.execute(prepared)
    second = await setup.runner.execute(prepared)

    assert first.question_html == "<p>value=4</p>"
    assert second.question_html == "<p>value=9</p>"
    assert first.instance != second.instance
    assert prepared.question_files.question_html == "<p>{{params.value}}</p>"


@pytest.mark.parametrize("adaptive", [False, True])
@pytest.mark.parametrize("solution", [None, ""])
async def test_absent_and_empty_solutions_are_preserved(
    setup: RunnerSetup, adaptive: bool, solution: str | None
) -> None:
    """Preserve the distinction between no solution and an empty solution template."""
    setup.question.isAdaptive = adaptive
    files = [
        file
        for file in setup.storage.load_files.return_value
        if file.filename != "solution.html"
    ]
    if solution is not None:
        files.append(FilePayload(filename="solution.html", content=solution))
    setup.storage.load_files.return_value = files
    setup.client.execute.return_value = {"output": {}}

    result = await setup.runner.run(setup.question.id)

    assert result.solution_html == solution


@pytest.mark.parametrize("language", [None, RuntimeLanguage.JAVASCRIPT])
async def test_missing_runtime_fails_before_execution(
    setup: RunnerSetup, language: RuntimeLanguage | None
) -> None:
    """Report unavailable default or requested runtimes without executing code."""
    setup.runtimes.get_default.return_value = None
    setup.runtimes.get_for_language.return_value = None

    with pytest.raises(RuntimeResolutionError, match="No enabled"):
        await setup.runner.run(setup.question.id, selection=language)

    setup.client.execute.assert_not_awaited()


async def test_missing_question_fails_before_loading_files(setup: RunnerSetup) -> None:
    """Preserve repository not-found errors without contacting storage or execution."""
    setup.questions.to_read.side_effect = QuestionNotFound(setup.question.id)

    with pytest.raises(QuestionNotFound):
        await setup.runner.run(setup.question.id)

    setup.storage.load_files.assert_not_awaited()
    setup.client.execute.assert_not_awaited()


async def test_missing_question_template_fails_before_execution(
    setup: RunnerSetup,
) -> None:
    """Require question.html before selecting or executing a generator."""
    setup.storage.load_files.return_value = [
        FilePayload(filename="server.py", content="")
    ]

    with pytest.raises(MissingQuestionFileError):
        await setup.runner.run(setup.question.id)

    setup.client.execute.assert_not_awaited()


@pytest.mark.parametrize(
    ("field", "value", "error_type"),
    [
        ("entry", "missing.py", InvalidEntryError),
        ("func_name", "  ", ConfigurationError),
    ],
)
async def test_invalid_runtime_configuration_fails_before_execution(
    setup: RunnerSetup, field: str, value: str, error_type: type[Exception]
) -> None:
    """Reject a selected runtime with a missing entry or empty function name."""
    setattr(setup.runtime, field, value)

    with pytest.raises(error_type):
        await setup.runner.run(setup.question.id)

    setup.client.execute.assert_not_awaited()


@pytest.mark.parametrize("status_code", [400, 502, 504])
async def test_client_http_failures_preserve_the_status_and_detail(
    setup: RunnerSetup, status_code: int
) -> None:
    """Keep execution failures useful to the caller without masking their cause."""
    setup.client.execute.side_effect = HTTPException(
        status_code, detail="client failure"
    )

    with pytest.raises(RuntimeExecutionError) as caught:
        await setup.runner.run(setup.question.id)

    assert caught.value.status_code == status_code
    assert caught.value.detail["execution_error"] == "client failure"
    setup.renderer.render.assert_not_called()


async def test_unexpected_client_failures_are_wrapped(setup: RunnerSetup) -> None:
    """Translate unexpected client exceptions to the existing execution error."""
    setup.client.execute.side_effect = RuntimeError("connection failed")

    with pytest.raises(RuntimeExecutionError) as caught:
        await setup.runner.run(setup.question.id)

    assert caught.value.status_code == 500
    assert isinstance(caught.value.__cause__, RuntimeError)


@pytest.mark.parametrize("response", [{}, {"output": None}])
async def test_missing_output_is_reported(setup: RunnerSetup, response: dict) -> None:
    """Reject absent output while allowing a valid empty output object."""
    setup.client.execute.return_value = response

    with pytest.raises(MissingRuntimeOutputError):
        await setup.runner.run(setup.question.id)


@pytest.mark.parametrize(
    "response",
    [
        None,
        [],
        {"output": []},
        {"output": "text"},
        {"output": {}, "logs": "text"},
        {"output": {}, "logs": [1]},
    ],
)
async def test_malformed_client_responses_are_rejected(
    setup: RunnerSetup, response: object
) -> None:
    """Reject malformed execution responses before passing them to the renderer."""
    setup.client.execute.return_value = response

    with pytest.raises(RuntimeExecutionError) as caught:
        await setup.runner.run(setup.question.id)

    assert caught.value.status_code == 502
    setup.renderer.render.assert_not_called()


async def test_override_uses_custom_entry_without_runtime_lookup(
    setup: RunnerSetup,
) -> None:
    """A preview may select a file that discovery ignores."""
    setup.storage.load_files.return_value.append(
        FilePayload(filename="server2.py", content="def build(): return {}")
    )
    prepared = await setup.runner.prepare(
        setup.question.id,
        selection=RuntimeEntryPoint(
            language=RuntimeLanguage.PYTHON, entry="server2.py", func_name="build"
        ),
    )
    assert isinstance(prepared, PreparedAdaptiveQuestion)
    assert prepared.runtime.entry == "server2.py"
    assert prepared.runtime.func_name == "build"
    setup.runtimes.get_default.assert_not_awaited()
    setup.runtimes.get_for_language.assert_not_awaited()


async def test_override_rejects_wrong_language_before_execution(
    setup: RunnerSetup,
) -> None:
    """Reject an existing JavaScript file selected for Python execution."""
    selection = RuntimeEntryPoint(language=RuntimeLanguage.PYTHON, entry="server.js")
    with pytest.raises(InvalidEntryError, match="extension"):
        await setup.runner.run(setup.question.id, selection=selection)
    setup.client.execute.assert_not_awaited()
