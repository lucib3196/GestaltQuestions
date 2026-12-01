from typing import Annotated

from fastapi import Depends

from backend.question.manager import QuestionManager
from backend.question.repository import QuestionRepository
from backend.question.services.question_table import QuestionQueryService
from backend.question.storage import QuestionStorage

from .core import SessionDep
from .storage import StorageDependency


def get_question_repository(
    session: SessionDep,
) -> QuestionRepository:
    return QuestionRepository(session)


QuestionRepositoryDependency = Annotated[
    QuestionRepository, Depends(get_question_repository)
]


def get_question_query(
    session: SessionDep,
) -> QuestionQueryService:
    return QuestionQueryService(session)


QuestionQueryDependency = Annotated[QuestionQueryService, Depends(get_question_query)]


def get_question_manager(
    session: SessionDep,
    storage: StorageDependency,
    repository: QuestionRepositoryDependency,
) -> QuestionManager:
    return QuestionManager(
        session=session,
        storage=QuestionStorage(storage=storage, repository=repository),
        repository=repository,
    )


QuestionManagerDependency = Annotated[QuestionManager, Depends(get_question_manager)]

__all__ = [
    "QuestionManagerDependency",
    "QuestionQueryDependency",
    "QuestionRepositoryDependency",
    "get_question_manager",
    "get_question_query",
    "get_question_repository",
]
