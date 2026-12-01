from typing import Annotated

from fastapi import Depends

from backend.api.questions.dependencies import (
    QuestionManagerDependency,
    QuestionRepositoryDependency,
    get_question_manager,
    get_question_repository,
)
from backend.question.services.question_table import QuestionQueryService

from .core import SessionDep


def get_question_query(
    session: SessionDep,
) -> QuestionQueryService:
    return QuestionQueryService(session)


QuestionQueryDependency = Annotated[QuestionQueryService, Depends(get_question_query)]

__all__ = [
    "QuestionManagerDependency",
    "QuestionQueryDependency",
    "QuestionRepositoryDependency",
    "get_question_manager",
    "get_question_query",
    "get_question_repository",
]
