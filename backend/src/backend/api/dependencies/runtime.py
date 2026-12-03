from typing import Annotated

from fastapi import Depends

from backend.api.questions.dependencies import QuestionManagerDependency
from backend.question_runtime.repository import QuestionRuntimeRepository
from backend.question_runtime.service.question_runtime import QuestionRunTimeService
from backend.question_runtime.service.runtime_sync import QuestionRunTimeSyncService
from backend.sandbox_client import SandboxClient

from .core import SessionDep, SettingDependency


def get_sandbox(app_settings: SettingDependency) -> SandboxClient:
    return SandboxClient(base_url=app_settings.SANDBOX_URL)


SandboxDependency = Annotated[SandboxClient, Depends(get_sandbox)]


def get_question_runtime_repository(session: SessionDep) -> QuestionRuntimeRepository:
    """Build the runtime repository for this request."""
    return QuestionRuntimeRepository(session)


QuestionRuntimeRepositoryDependency = Annotated[
    QuestionRuntimeRepository, Depends(get_question_runtime_repository)
]


def get_question_runtime_service(
    qm: QuestionManagerDependency,
    runtime_db: QuestionRuntimeRepositoryDependency,
    sandbox: SandboxDependency,
) -> QuestionRunTimeService:
    return QuestionRunTimeService(qm, runtime_db, sandbox)


QuestionRuntimeServiceDependency = Annotated[
    QuestionRunTimeService, Depends(get_question_runtime_service)
]


def get_runtime_sync(
    runtime_db: QuestionRuntimeRepositoryDependency,
) -> QuestionRunTimeSyncService:
    return QuestionRunTimeSyncService(runtime_db)


QuestionRuntimeSyncDependency = Annotated[
    QuestionRunTimeSyncService,
    Depends(get_runtime_sync),
]

__all__ = [
    "QuestionRuntimeRepositoryDependency",
    "QuestionRuntimeServiceDependency",
    "QuestionRuntimeSyncDependency",
    "SandboxDependency",
    "get_question_runtime_repository",
    "get_question_runtime_service",
    "get_runtime_sync",
    "get_sandbox",
]
