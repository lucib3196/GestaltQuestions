"""Prepare saved questions and execute their generators without persistence."""

from typing import Any
from uuid import UUID

from fastapi import HTTPException

from backend.core import logger
from backend.question.repository import QuestionRepository
from backend.question.storage.storage import QuestionStorage
from backend.runtime.exceptions import (
    ConfigurationError,
    InvalidEntryError,
    MissingRuntimeOutputError,
    RuntimeExecutionError,
    RuntimeResolutionError,
)
from backend.runtime.model import (
    PreparedAdaptiveQuestion,
    PreparedQuestion,
    PreparedStaticQuestion,
    QuestionFiles,
    RenderedQuestionBundle,
    RuntimeExecutionConfig,
    RunTimeConfigBase,
    RuntimeLanguage,
)
from backend.runtime.parser import TemplateParser
from backend.runtime.repository.runtime import QuestionRuntimeRepository
from backend.sandbox_client import SandboxClient
from backend.src.backend.runtime.model import QuestionRunTime

RuntimeSelection = RuntimeLanguage | RunTimeConfigBase | None


class QuestionRunner:
    """Render questions after callers authorize access to their contents."""

    def __init__(
        self,
        questions: QuestionRepository,
        storage: QuestionStorage,
        runtimes: QuestionRuntimeRepository,
        client: SandboxClient,
        parser: TemplateParser,
    ) -> None:
        """Bind persistence, file loading, execution, and template rendering."""
        self._questions = questions
        self._storage = storage
        self._runtimes = runtimes
        self._client = client
        self._parser = parser

    async def prepare(
        self, question_id: UUID, *, selection: RuntimeSelection = None
    ) -> PreparedQuestion:
        """Load metadata, templates, and runtime settings without execution."""
        question = self._questions.to_read(question_id)
        question_files = QuestionFiles.from_file_data(
            await self._storage.load_files(question_id)
        )
        if not question.isAdaptive:
            return PreparedStaticQuestion(qmeta=question, question_files=question_files)

        runtime = await self._build_execution_config(
            question_id, question_files, selection=selection
        )

        return PreparedAdaptiveQuestion(
            qmeta=question,
            question_files=question_files,
            runtime=runtime,
        )

    async def execute(self, prepared: PreparedQuestion) -> RenderedQuestionBundle:
        """Execute when adaptive and return the rendered question without saving it."""
        files = prepared.question_files
        if isinstance(prepared, PreparedStaticQuestion):
            return RenderedQuestionBundle(
                qmeta=prepared.qmeta,
                question_html=files.question_html,
                solution_html=files.solution_html,
            )

        response = await self._execute_runtime(prepared)
        question_id = str(prepared.qmeta.id)
        output = response.get("output")
        if output is None:
            raise MissingRuntimeOutputError(question_id)
        if not isinstance(output, dict):
            raise RuntimeExecutionError(
                question_id,
                detail="Sandbox output must be an object.",
                status_code=502,
            )
        logs = response.get("logs", [])
        if not isinstance(logs, list) or any(not isinstance(log, str) for log in logs):
            raise RuntimeExecutionError(
                question_id,
                detail="Sandbox logs must be a list of strings.",
                status_code=502,
            )

        return RenderedQuestionBundle(
            qmeta=prepared.qmeta,
            question_html=self._parser.render(files.question_html, output),
            solution_html=(
                self._parser.render(files.solution_html, output)
                if files.solution_html is not None
                else None
            ),
            logs=logs,
            quiz_data=output,
        )

    async def run(
        self, question_id: UUID, *, selection: RuntimeSelection = None
    ) -> RenderedQuestionBundle:
        """Prepare and execute a question in one call."""
        prepared = await self.prepare(question_id, selection=selection)
        return await self.execute(prepared)

    async def _execute_runtime(
        self, prepared: PreparedAdaptiveQuestion
    ) -> dict[str, Any]:
        """Execute the selected runtime and translate client failures."""
        question_id = str(prepared.qmeta.id)
        try:
            response = await self._client.execute(
                prepared.runtime.model_dump(mode="json")
            )
        except HTTPException as exc:
            raise RuntimeExecutionError(
                question_id, detail=exc.detail, status_code=exc.status_code
            ) from exc
        except Exception as exc:
            logger.exception(
                "Unexpected error executing runtime for question %s", question_id
            )
            raise RuntimeExecutionError(
                question_id, detail="An unexpected error occurred."
            ) from exc

        if not isinstance(response, dict):
            raise RuntimeExecutionError(
                question_id,
                detail="Sandbox response must be an object.",
                status_code=502,
            )
        return response

    async def _build_execution_config(
        self,
        question_id: UUID,
        question_files: QuestionFiles,
        *,
        selection: RuntimeSelection = None,
    ) -> RuntimeExecutionConfig:
        """Resolve the selected runtime and attach execution files."""

        runtime: RunTimeConfigBase | None

        match selection:
            case RunTimeConfigBase():
                runtime = selection

            case RuntimeLanguage():
                runtime = await self._runtimes.get_for_language(
                    question_id,
                    selection,
                )

            case None:
                runtime = await self._runtimes.get_default(question_id)

            case _:
                raise ConfigurationError("Invalid runtime selection.")

        if runtime is None:
            raise RuntimeResolutionError(
                f"No enabled runtime found for '{selection or 'default'}'."
            )

        if runtime.entry not in question_files.files:
            raise InvalidEntryError(
                f"Runtime entry '{runtime.entry}' was not found "
                "in the question files."
            )

        if not runtime.func_name.strip():
            raise ConfigurationError("The runtime function name must not be empty.")

        return RuntimeExecutionConfig(
            language=runtime.language,
            entry=runtime.entry,
            func_name=runtime.func_name,
            files=question_files.files,
        )
