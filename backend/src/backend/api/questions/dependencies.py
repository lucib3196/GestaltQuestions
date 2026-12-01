from typing import Annotated

from fastapi import Depends

from backend.api.dependencies.core import SessionDep
from backend.api.dependencies.storage import StorageDependency
from backend.api.resources.dependencies import ResourceGrantsDep, ResourceRepoDep
from backend.question.manager import QuestionManager
from backend.question.manager.authorizer import QuestionAuthorizer
from backend.question.repository import QuestionRepository
from backend.question.services import QuestionBookmarkService
from backend.question.storage import QuestionStorage


def get_question_repository(session: SessionDep) -> QuestionRepository:
    """Build the question repository for this request."""
    return QuestionRepository(session)


QuestionRepositoryDependency = Annotated[
    QuestionRepository, Depends(get_question_repository)
]


def get_question_bookmark_service(session: SessionDep) -> QuestionBookmarkService:
    """Build the bookmark service for this request."""
    return QuestionBookmarkService(session)


QuestionBookmarkDep = Annotated[
    QuestionBookmarkService, Depends(get_question_bookmark_service)
]


def get_question_storage(
    storage: StorageDependency,
    repository: QuestionRepositoryDependency,
) -> QuestionStorage:
    """Bind question files to the configured storage backend."""
    return QuestionStorage(storage=storage, repository=repository)


QuestionStorageDependency = Annotated[QuestionStorage, Depends(get_question_storage)]


def get_question_manager(
    session: SessionDep,
    storage: QuestionStorageDependency,
    repository: QuestionRepositoryDependency,
    resources: ResourceRepoDep,
    grants: ResourceGrantsDep,
) -> QuestionManager:
    """Build the question manager with its storage and resource authorization."""
    return QuestionManager(
        session=session,
        storage=storage,
        repository=repository,
        resources=resources,
        authorizer=QuestionAuthorizer(resources, grants),
    )


QuestionManagerDependency = Annotated[QuestionManager, Depends(get_question_manager)]
