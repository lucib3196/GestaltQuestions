from typing import Annotated
from uuid import UUID

from fastapi import Depends

from backend.api.dependencies.core import SessionDep
from backend.api.dependencies.storage import StorageDependency
from backend.api.dependencies.users import DeveloperActorDep, DeveloperProfileDependency
from backend.api.resources.dependencies import ResourceGrantsDep, ResourceRepoDep
from backend.question.download.download import QuestionDownload
from backend.question.importer.service import QuestionImportService
from backend.question.manager import QuestionManager
from backend.question.manager.authorizer import QuestionAuthorizer
from backend.question.repository import QuestionRepository
from backend.question.services import QuestionBookmarkService
from backend.question.services.question_table import QuestionQueryService
from backend.question.storage import QuestionStorage
from backend.question_runtime.service.runtime_db import QuestionRuntimeDB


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
        runtime_db=QuestionRuntimeDB(session),
    )


QuestionDownloadDep = Annotated[QuestionDownload, Depends(get_question_download)]


def get_question_authorizer(
    resources: ResourceRepoDep, grants: ResourceGrantsDep
) -> QuestionAuthorizer:
    """Build the question authorizer for this request."""
    return QuestionAuthorizer(resources, grants)


QuestionAuthorizerDep = Annotated[QuestionAuthorizer, Depends(get_question_authorizer)]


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
    session: SessionDep, manager: QuestionManagerDependency, profiles: DeveloperProfileDependency
) -> QuestionImportService:
    return QuestionImportService(session, manager, profiles)


QuestionImporterDependency = Annotated[
    QuestionImportService, Depends(get_question_importer)
]


def get_question_query(
    session: SessionDep,
) -> QuestionQueryService:
    return QuestionQueryService(session)


QuestionQueryDependency = Annotated[QuestionQueryService, Depends(get_question_query)]
# Authorization Specific


def require_question_download(
    question_id: UUID,
    actor: DeveloperActorDep,
    authorizer: QuestionAuthorizerDep,
) -> UUID:
    """Authorize the requested question before reading any downloadable files."""
    try:
        authorizer.require_action(actor, question_id, QuestionAction.DOWNLOAD)
    except ResourceAccessDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Question download denied"
        ) from exc
    return question_id
