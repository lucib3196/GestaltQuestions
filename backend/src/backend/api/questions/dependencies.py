from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException
from starlette import status

"""Expose question-list searches with their declared request and response models."""


from backend.api.dependencies.core import SessionDep
from backend.api.dependencies.storage import StorageDependency
from backend.api.dependencies.users import DeveloperActorDep, DeveloperProfileDependency
from backend.api.resources.dependencies import ResourceAccessRepoDep, ResourceRepoDep
from backend.question.download.download import QuestionDownload
from backend.question.importer.service import QuestionImportService
from backend.question.manager import QuestionManager
from backend.question.manager.authorizer import QuestionAction, QuestionAuthorizer
from backend.question.repository import QuestionRepository
from backend.question.resolvers.collection_access import (
    CollectionQuestionAccessResolver,
)
from backend.question.resolvers.question_access import QuestionAccessResolver
from backend.question.services import QuestionBookmarkService
from backend.question.storage import QuestionStorage
from backend.question.tables import QuestionTables
from backend.resources import DirectAccessProvider, ResourceType
from backend.resources.exceptions import ResourceAccessDenied
from backend.runtime.repository import QuestionRuntimeRepository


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


def get_question_download(
    session: SessionDep,
    storage: QuestionStorageDependency,
    repository: QuestionRepositoryDependency,
) -> QuestionDownload:
    """Build the question downloader for this request."""
    return QuestionDownload(
        storage=storage,
        repository=repository,
        runtime_db=QuestionRuntimeRepository(session),
    )


QuestionDownloadDep = Annotated[QuestionDownload, Depends(get_question_download)]


def get_question_access_resolver(
    session: SessionDep,
    resources: ResourceRepoDep,
    grants: ResourceAccessRepoDep,
) -> QuestionAccessResolver:
    """Combine direct and inherited question access for this request."""
    return QuestionAccessResolver(
        direct=DirectAccessProvider(
            resources,
            grants,
            resource_type=ResourceType.QUESTION,
        ),
        inherited=CollectionQuestionAccessResolver(session),
    )


QuestionAccessResolverDep = Annotated[
    QuestionAccessResolver,
    Depends(get_question_access_resolver),
]


def get_question_authorizer(
    access: QuestionAccessResolverDep,
) -> QuestionAuthorizer:
    """Bind the question policy to the request's access resolver."""
    return QuestionAuthorizer(access)


QuestionAuthorizerDep = Annotated[
    QuestionAuthorizer,
    Depends(get_question_authorizer),
]


def get_question_manager(
    session: SessionDep,
    storage: QuestionStorageDependency,
    repository: QuestionRepositoryDependency,
    resources: ResourceRepoDep,
    authorizer: QuestionAuthorizerDep,
) -> QuestionManager:
    """Build the question manager with its storage and resource authorization."""
    return QuestionManager(
        session=session,
        storage=storage,
        repository=repository,
        resources=resources,
        authorizer=authorizer,
    )


QuestionManagerDependency = Annotated[QuestionManager, Depends(get_question_manager)]


def get_question_importer(
    session: SessionDep,
    manager: QuestionManagerDependency,
    profiles: DeveloperProfileDependency,
) -> QuestionImportService:
    return QuestionImportService(session, manager)


QuestionImporterDependency = Annotated[
    QuestionImportService, Depends(get_question_importer)
]


# Authorization Specific


def require_question_action(
    action: QuestionAction,
) -> Callable[..., None]:
    """Build a dependency that requires the specified question action."""

    def authorize(
        question_id: UUID,
        actor: DeveloperActorDep,
        authorizer: QuestionAuthorizerDep,
    ) -> None:
        """Check the actor's access before the endpoint runs."""
        try:
            authorizer.require(actor, question_id, action)
        except ResourceAccessDenied as exc:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Question action denied.",
            ) from exc

    return authorize


def require_question_download(
    question_id: UUID,
    actor: DeveloperActorDep,
    authorizer: QuestionAuthorizerDep,
) -> UUID:
    """Authorize the requested question before reading any downloadable files."""
    try:
        authorizer.require(actor, question_id, QuestionAction.DOWNLOAD)
    except ResourceAccessDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Question download denied"
        ) from exc
    return question_id


def get_question_tables(session: SessionDep) -> QuestionTables:
    """Configure the validated question-list executors for this request."""
    return QuestionTables(session)


QuestionTablesDep = Annotated[QuestionTables, Depends(get_question_tables)]
