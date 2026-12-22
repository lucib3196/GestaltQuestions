"""Execute questions and manage their runtime configurations."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from backend.api.question.dependencies import (
    QuestionRepositoryDependency,
    QuestionStorageDependency,
    require_question_action,
)
from backend.question.manager.authorizer import QuestionAction
from backend.runtime.model import (
    QuestionRuntimeBase,
    QuestionRuntimeRead,
    RenderedQuestionBundle,
    RuntimeLanguage,
)

from .dependencies import QuestionRunnerDep, RuntimeRepositoryDep, RuntimeSyncDep
from .http_errors import runtime_http_errors

router = APIRouter(
    prefix="/questions/{question_id}/runtimes",
    tags=["Runtime"],
)


@router.post(
    "/execute",
    response_model=RenderedQuestionBundle,
    dependencies=[Depends(require_question_action(QuestionAction.EXECUTE))],
)
async def execute_question(
    question_id: UUID,
    runner: QuestionRunnerDep,
    language: Annotated[RuntimeLanguage | None, Query()] = None,
) -> RenderedQuestionBundle:
    """Execute an explicit language or the default runtime without saving a variant."""
    with runtime_http_errors():
        return await runner.run(question_id, selection=language)


@router.get(
    "/",
    response_model=list[QuestionRuntimeRead],
    dependencies=[Depends(require_question_action(QuestionAction.READ_RUNTIMES))],
)
async def get_runtimes(
    question_id: UUID,
    questions: QuestionRepositoryDependency,
    runtimes: RuntimeRepositoryDep,
    include_disabled: Annotated[bool, Query()] = True,
) -> list[QuestionRuntimeRead]:
    """List configurations for an existing question, including disabled ones by default."""
    with runtime_http_errors():
        questions.to_read(question_id)
        records = await runtimes.list_question_runtimes(
            question_id, include_disabled=include_disabled
        )
        return [
            QuestionRuntimeRead.model_validate(record, from_attributes=True)
            for record in records
        ]


@router.put(
    "/",
    response_model=list[QuestionRuntimeRead],
    dependencies=[Depends(require_question_action(QuestionAction.CONFIGURE_RUNTIMES))],
)
async def set_runtimes(
    question_id: UUID,
    payload: list[QuestionRuntimeBase],
    questions: QuestionRepositoryDependency,
    storage: QuestionStorageDependency,
    sync: RuntimeSyncDep,
) -> list[QuestionRuntimeRead]:
    """Replace configurations with manual definitions; an empty list clears them."""
    with runtime_http_errors():
        questions.to_read(question_id)
        filenames = await storage.list_filenames(question_id) if payload else []
        records = await sync.set_runtimes(question_id, payload, filenames)
        return [
            QuestionRuntimeRead.model_validate(record, from_attributes=True)
            for record in records
        ]


@router.post(
    "/sync-from-files",
    response_model=list[QuestionRuntimeRead],
    dependencies=[Depends(require_question_action(QuestionAction.CONFIGURE_RUNTIMES))],
)
async def sync_runtimes(
    question_id: UUID,
    questions: QuestionRepositoryDependency,
    storage: QuestionStorageDependency,
    sync: RuntimeSyncDep,
    overwrite_manual: Annotated[bool, Query()] = False,
) -> list[QuestionRuntimeRead]:
    """Reconcile stored configurations with saved files and return the result."""
    with runtime_http_errors():
        questions.to_read(question_id)
        filenames = await storage.list_filenames(question_id)
        records = await sync.sync_from_files(
            question_id, filenames, overwrite_manual=overwrite_manual
        )
        return [
            QuestionRuntimeRead.model_validate(record, from_attributes=True)
            for record in records
        ]
