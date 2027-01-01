"""Execute questions and manage their runtime configurations."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from backend.api.developer.dependencies import DeveloperActorDep
from backend.api.question.dependencies import (
    QuestionManagerDependency,
    QuestionRepositoryDependency,
    require_question_action,
)
from backend.question.manager.authorizer import QuestionAction
from backend.runtime import (
    RenderedQuestion,
    RuntimeConfig,
    RuntimeConfigRead,
    RuntimeLanguage,
    RuntimeSettings,
)

from .dependencies import QuestionRunnerDep, RuntimeRepositoryDep
from .http_errors import runtime_http_errors

router = APIRouter(
    prefix="/questions/{question_id}/runtimes",
    tags=["Runtime"],
)


@router.post(
    "/execute",
    response_model=RenderedQuestion,
    dependencies=[Depends(require_question_action(QuestionAction.EXECUTE))],
)
async def execute_question(
    question_id: UUID,
    runner: QuestionRunnerDep,
    language: Annotated[RuntimeLanguage | None, Query()] = None,
) -> RenderedQuestion:
    """Execute an explicit language or the default runtime without saving a variant."""
    with runtime_http_errors():
        return await runner.run(question_id, selection=language)


@router.get(
    "/",
    response_model=list[RuntimeConfigRead],
    dependencies=[Depends(require_question_action(QuestionAction.READ_RUNTIMES))],
)
async def get_runtimes(
    question_id: UUID,
    questions: QuestionRepositoryDependency,
    runtimes: RuntimeRepositoryDep,
    include_disabled: Annotated[bool, Query()] = True,
) -> list[RuntimeConfigRead]:
    """List configurations for an existing question, including disabled ones by default."""
    with runtime_http_errors():
        questions.to_read(question_id)
        records = runtimes.list_for_question(
            question_id, include_disabled=include_disabled
        )
        return [
            RuntimeConfigRead.model_validate(record, from_attributes=True)
            for record in records
        ]


@router.put(
    "/",
    response_model=list[RuntimeConfigRead],
    dependencies=[Depends(require_question_action(QuestionAction.CONFIGURE_RUNTIMES))],
)
async def set_runtimes(
    question_id: UUID,
    payload: list[RuntimeConfig],
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> list[RuntimeConfigRead]:
    """Replace configurations with manual definitions; an empty list clears them."""
    with runtime_http_errors():
        records = await manager.replace_runtime_configurations(
            actor, question_id, payload
        )
        return [
            RuntimeConfigRead.model_validate(record, from_attributes=True)
            for record in records
        ]


@router.post(
    "/sync-from-files",
    response_model=list[RuntimeConfigRead],
    dependencies=[Depends(require_question_action(QuestionAction.CONFIGURE_RUNTIMES))],
)
async def sync_runtimes(
    question_id: UUID,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
    overwrite_manual: Annotated[bool, Query()] = False,
) -> list[RuntimeConfigRead]:
    """Reconcile stored configurations with saved files and return the result."""
    with runtime_http_errors():
        records = await manager.sync_runtimes(
            actor, question_id, overwrite_manual=overwrite_manual
        )
        return [
            RuntimeConfigRead.model_validate(record, from_attributes=True)
            for record in records
        ]


@router.put(
    "/{language}/default",
    response_model=list[RuntimeConfigRead],
    dependencies=[Depends(require_question_action(QuestionAction.CONFIGURE_RUNTIMES))],
)
def set_default_runtime(
    question_id: UUID,
    language: RuntimeLanguage,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> list[RuntimeConfigRead]:
    """Set the default runtime without changing its configuration."""
    with runtime_http_errors():
        records = manager.set_default_runtime(actor, question_id, language)
        return [
            RuntimeConfigRead.model_validate(record, from_attributes=True)
            for record in records
        ]


@router.put(
    "/{language}",
    response_model=list[RuntimeConfigRead],
    dependencies=[Depends(require_question_action(QuestionAction.CONFIGURE_RUNTIMES))],
)
async def configure_runtime(
    question_id: UUID,
    language: RuntimeLanguage,
    payload: RuntimeSettings,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> list[RuntimeConfigRead]:
    """Create or replace one manual runtime configuration."""
    with runtime_http_errors():
        configuration = RuntimeConfig(language=language, **payload.model_dump())
        records = await manager.configure_runtime(actor, question_id, configuration)
        return [
            RuntimeConfigRead.model_validate(record, from_attributes=True)
            for record in records
        ]


@router.post(
    "/{language}/reset",
    response_model=list[RuntimeConfigRead],
    dependencies=[Depends(require_question_action(QuestionAction.CONFIGURE_RUNTIMES))],
)
async def reset_runtime(
    question_id: UUID,
    language: RuntimeLanguage,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> list[RuntimeConfigRead]:
    """Restore the conventional generator for one language."""
    with runtime_http_errors():
        records = await manager.reset_runtime(actor, question_id, language)
        return [
            RuntimeConfigRead.model_validate(record, from_attributes=True)
            for record in records
        ]
