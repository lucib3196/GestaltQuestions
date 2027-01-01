"""Compose question dependencies and scope-specific authorization."""

from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException
from starlette import status

from backend.api.dependencies import SessionDep
from backend.api.developer.dependencies import DeveloperActorDep
from backend.api.resources.dependencies import ResourceAccessRepoDep, ResourceRepoDep
from backend.api.storage.dependencies import StorageDependency
from backend.developer.model import DeveloperProfile
from backend.question.access_breakdown.reader import QuestionAccessReader
from backend.question.access_breakdown.service import QuestionAccessBreakdownService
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
from backend.resources import DirectAccessProvider, ResourceAction, ResourceType
from backend.resources.exceptions import ResourceAccessDenied
from backend.resources.providers.public_access import PublicAccessResolver
from backend.runtime import RuntimeSync
from backend.runtime.repository import QuestionRuntimeRepository

# =============================================================================
# Persistence and saved question files
# =============================================================================


def get_question_repository(session: SessionDep) -> QuestionRepository:
    """Build the question repository for this request."""
    return QuestionRepository(session)


QuestionRepositoryDependency = Annotated[
    QuestionRepository, Depends(get_question_repository)
]


def get_question_storage(
    storage: StorageDependency,
    repository: QuestionRepositoryDependency,
) -> QuestionStorage:
    """Bind question files to the configured storage backend."""
    return QuestionStorage(storage=storage, repository=repository)


QuestionStorageDependency = Annotated[QuestionStorage, Depends(get_question_storage)]

# =============================================================================
# Management authorization: ownership, direct grants, and collection access
# =============================================================================


def get_management_question_access_resolver(
    session: SessionDep,
    resources: ResourceRepoDep,
    grants: ResourceAccessRepoDep,
) -> QuestionAccessResolver:
    """Resolve individual management access without a publication fallback."""
    return QuestionAccessResolver(
        direct=DirectAccessProvider(
            resources,
            grants,
            resource_type=ResourceType.QUESTION,
        ),
        inherited=CollectionQuestionAccessResolver(session),
    )


ManagementQuestionAccessResolverDep = Annotated[
    QuestionAccessResolver, Depends(get_management_question_access_resolver)
]


def get_management_question_authorizer(
    access: ManagementQuestionAccessResolverDep,
) -> QuestionAuthorizer:
    """Apply the question policy to individual and inherited access."""
    return QuestionAuthorizer(access)


ManagementQuestionAuthorizerDep = Annotated[
    QuestionAuthorizer, Depends(get_management_question_authorizer)
]

# =============================================================================
# Question access breakdown and direct grant previews
# =============================================================================


def get_question_access_reader(
    session: SessionDep,
) -> QuestionAccessReader:
    """Build the question access reader for this request."""
    return QuestionAccessReader(session)


QuestionAccessReaderDep = Annotated[
    QuestionAccessReader,
    Depends(get_question_access_reader),
]


def get_question_access_breakdown(
    resources: ResourceRepoDep,
    grants: ResourceAccessRepoDep,
    reader: QuestionAccessReaderDep,
) -> QuestionAccessBreakdownService:
    """Build the service for explaining and previewing question access."""
    return QuestionAccessBreakdownService(
        resources=resources,
        grants=grants,
        reader=reader,
    )


QuestionAccessBreakdownDep = Annotated[
    QuestionAccessBreakdownService,
    Depends(get_question_access_breakdown),
]

# =============================================================================
# Public authorization: published questions resolve to VIEW
# Identity requirements are composed separately by the consuming route.
# =============================================================================


def get_public_question_access_resolver(
    resources: ResourceRepoDep,
) -> PublicAccessResolver[DeveloperProfile]:
    """Resolve publication access independently of individual grants."""
    return PublicAccessResolver[DeveloperProfile](
        resources,
        resource_type=ResourceType.QUESTION,
    )


PublicQuestionAccessResolverDep = Annotated[
    PublicAccessResolver[DeveloperProfile], Depends(get_public_question_access_resolver)
]


def get_public_question_authorizer(
    access: PublicQuestionAccessResolverDep,
) -> QuestionAuthorizer:
    """Apply the existing question policy to published VIEW access."""
    return QuestionAuthorizer(access)


PublicQuestionAuthorizerDep = Annotated[
    QuestionAuthorizer, Depends(get_public_question_authorizer)
]

# =============================================================================
# Question management: always use management-scoped authorization
# =============================================================================


def get_question_manager(
    session: SessionDep,
    storage: QuestionStorageDependency,
    repository: QuestionRepositoryDependency,
    resources: ResourceRepoDep,
    authorizer: ManagementQuestionAuthorizerDep,
) -> QuestionManager:
    """Build the question manager with individual access authorization."""
    return QuestionManager(
        session=session,
        storage=storage,
        repository=repository,
        resources=resources,
        runtime_sync=RuntimeSync(session, QuestionRuntimeRepository(session)),
        authorizer=authorizer,
    )


QuestionManagerDependency = Annotated[QuestionManager, Depends(get_question_manager)]

# =============================================================================
# Bookmarks and question-list queries
# =============================================================================


def get_question_bookmark_service(session: SessionDep) -> QuestionBookmarkService:
    """Build the bookmark service for this request."""
    return QuestionBookmarkService(session)


QuestionBookmarkDep = Annotated[
    QuestionBookmarkService, Depends(get_question_bookmark_service)
]


def get_question_tables(session: SessionDep) -> QuestionTables:
    """Configure the validated question-list executors for this request."""
    return QuestionTables(session)


QuestionTablesDep = Annotated[QuestionTables, Depends(get_question_tables)]

# =============================================================================
# Import and export construction; route guards authorize their use
# =============================================================================


def get_question_importer(
    session: SessionDep,
    manager: QuestionManagerDependency,
) -> QuestionImportService:
    """Build the importer using the management-scoped question manager."""
    return QuestionImportService(session, manager)


QuestionImporterDependency = Annotated[
    QuestionImportService, Depends(get_question_importer)
]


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

# =============================================================================
# Route guards: management access and existing developer identity
# =============================================================================


def require_management_question_action(
    action: ResourceAction | QuestionAction,
) -> Callable[..., None]:
    """Build a guard requiring individual permission for a question action."""

    def authorize(
        question_id: UUID,
        actor: DeveloperActorDep,
        authorizer: ManagementQuestionAuthorizerDep,
    ) -> None:
        """Check the developer's individual access before the endpoint runs."""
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
    authorizer: ManagementQuestionAuthorizerDep,
) -> UUID:
    """Authorize individual download access before loading files."""
    try:
        authorizer.require(actor, question_id, QuestionAction.DOWNLOAD)
    except ResourceAccessDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Question download denied"
        ) from exc
    return question_id


# =============================================================================
# Route guards: publication access only; no identity requirement is implied
# =============================================================================


def require_public_question_action(
    action: ResourceAction | QuestionAction,
) -> Callable[..., None]:
    """Build a guard that authorizes an action through publication only."""

    def authorize(
        question_id: UUID,
        authorizer: PublicQuestionAuthorizerDep,
    ) -> None:
        """Check published access without using the caller's individual grants."""
        try:
            authorizer.require(None, question_id, action)
        except ResourceAccessDenied as exc:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Public question action denied.",
            ) from exc

    return authorize


# =============================================================================
# Compatibility names: existing consumers retain management authorization
# =============================================================================

get_question_access_resolver = get_management_question_access_resolver
QuestionAccessResolverDep = ManagementQuestionAccessResolverDep
get_question_authorizer = get_management_question_authorizer
QuestionAuthorizerDep = ManagementQuestionAuthorizerDep
require_question_action = require_management_question_action
