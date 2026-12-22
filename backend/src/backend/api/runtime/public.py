"""Execute published questions and list enabled runtimes without authentication."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from backend.api.question.dependencies import (
    QuestionRepositoryDependency,
    require_public_question_action,
)
from backend.question.manager.authorizer import QuestionAction
from backend.runtime import RenderedQuestion, RuntimeConfigRead, RuntimeLanguage

from .dependencies import QuestionRunnerDep, RuntimeRepositoryDep
from .http_errors import runtime_http_errors

router = APIRouter(
    prefix="/public/questions/{question_id}/runtimes",
    tags=["Runtime"],
)


@router.post(
    "/execute",
    response_model=RenderedQuestion,
    dependencies=[Depends(require_public_question_action(QuestionAction.EXECUTE))],
)
async def execute_public_question(
    question_id: UUID,
    runner: QuestionRunnerDep,
    language: Annotated[RuntimeLanguage | None, Query()] = None,
) -> RenderedQuestion:
    """Execute a published question using an explicit language or its default."""
    with runtime_http_errors():
        return await runner.run(question_id, selection=language)


@router.get(
    "/",
    response_model=list[RuntimeConfigRead],
    dependencies=[
        Depends(require_public_question_action(QuestionAction.READ_RUNTIMES))
    ],
)
async def get_public_runtimes(
    question_id: UUID,
    questions: QuestionRepositoryDependency,
    runtimes: RuntimeRepositoryDep,
) -> list[RuntimeConfigRead]:
    """List only enabled configurations belonging to a published question."""
    with runtime_http_errors():
        questions.to_read(question_id)
        records = await runtimes.list_for_question(question_id, include_disabled=False)
        return [
            RuntimeConfigRead.model_validate(record, from_attributes=True)
            for record in records
        ]
