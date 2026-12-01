from typing import Annotated

from backend.developer.questions import DeveloperQuestionService
from backend.developer.questions.authorizer import DeveloperQuestionAuthorizer
from backend.question.access.services.question_access_service import (
    QuestionAccessService,
)
from backend.question.access.services.question_sharing import QuestionSharing
from fastapi import Depends

from backend.api.dependencies import (
    QuestionManagerDependency,
    QuestionRepositoryDependency,
    QuestionRuntimeDBDependency,
)
from backend.api.dependencies.core import SessionDep
from backend.developer.export.service import DeveloperDownloadService
from backend.question.export import QuestionDownload
from backend.resources.access.access import AccessManager
from backend.resources.repository.repositories import (
    ResourceAccessRepository,
    ResourceRepository,
)

from .collections import QuestionCollectionAccessReaderDependency
from .profiles import DeveloperProfileDependency


def get_question_access(
    session: SessionDep,
    profile: DeveloperProfileDependency,
    access_reader: QuestionCollectionAccessReaderDependency,
) -> QuestionAccessService:
    """Build question access around the resource access tables."""
    return QuestionAccessService(
        session=session,
        grants=AccessManager(session, ResourceAccessRepository(session)),
        resources=ResourceRepository(session),
        profile_service=profile,
        access_reader=access_reader,
    )


QuestionAccessDependency = Annotated[
    QuestionAccessService,
    Depends(get_question_access),
]


def get_question_sharing(
    question_access: QuestionAccessDependency,
) -> QuestionSharing:
    return QuestionSharing(question_access)


QuestionSharingDependency = Annotated[
    QuestionSharing,
    Depends(get_question_sharing),
]


def get_developer_question_authorizer(
    question_access: QuestionAccessDependency,
    profile: DeveloperProfileDependency,
) -> DeveloperQuestionAuthorizer:
    return DeveloperQuestionAuthorizer(
        question_access=question_access,
        profile=profile,
    )


QuestionAuthorizer = Annotated[
    DeveloperQuestionAuthorizer,
    Depends(get_developer_question_authorizer),
]


def get_dev_question_manager(
    session: SessionDep,
    qm: QuestionManagerDependency,
    profile: DeveloperProfileDependency,
    authorizer: QuestionAuthorizer,
) -> DeveloperQuestionService:
    return DeveloperQuestionService(
        session,
        qm,
        profile,
        authorizer,
    )


DevQManager = Annotated[
    DeveloperQuestionService,
    Depends(get_dev_question_manager),
]


def get_dev_exporter(
    question_manager: QuestionManagerDependency,
    authorizer: QuestionAuthorizer,
    repository: QuestionRepositoryDependency,
    runtime_db: QuestionRuntimeDBDependency,
) -> DeveloperDownloadService:
    downloader = QuestionDownload(
        question_manager=question_manager,
        repository=repository,
        runtime_db=runtime_db,
    )
    return DeveloperDownloadService(
        authorizer=authorizer,
        downloader=downloader,
    )


ExporterDep = Annotated[
    DeveloperDownloadService,
    Depends(get_dev_exporter),
]
