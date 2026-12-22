"""Build request-scoped runtime dependencies using the shared session."""

from typing import Annotated

from fastapi import Depends, HTTPException

from backend.api.dependencies.core import SessionDep, SettingDependency
from backend.api.questions.dependencies import (
    QuestionRepositoryDependency,
    QuestionStorageDependency,
)
from backend.runtime.parser import TemplateParser
from backend.runtime.repository.runtime import QuestionRuntimeRepository
from backend.runtime.service.resolver import RuntimeResolver
from backend.runtime.service.runtime import QuestionRunner
from backend.runtime.service.sync import RuntimeSync
from backend.sandbox_client import SandboxClient


def get_runtime_repository(session: SessionDep) -> QuestionRuntimeRepository:
    """Bind runtime persistence to the request's session."""
    return QuestionRuntimeRepository(session)


RuntimeRepositoryDep = Annotated[
    QuestionRuntimeRepository, Depends(get_runtime_repository)
]


def get_question_runner(
    questions: QuestionRepositoryDependency,
    storage: QuestionStorageDependency,
    runtimes: RuntimeRepositoryDep,
    settings: SettingDependency,
) -> QuestionRunner:
    """Combine saved questions, runtime configuration, and sandbox execution."""
    if not settings.SANDBOX_URL:
        raise HTTPException(status_code=503, detail="The sandbox is not configured.")
    return QuestionRunner(
        questions=questions,
        storage=storage,
        runtimes=runtimes,
        client=SandboxClient(base_url=settings.SANDBOX_URL),
        parser=TemplateParser(),
    )


QuestionRunnerDep = Annotated[QuestionRunner, Depends(get_question_runner)]


def get_runtime_sync(
    session: SessionDep,
    runtimes: RuntimeRepositoryDep,
) -> RuntimeSync:
    """Build configuration persistence with the same request session."""
    return RuntimeSync(session=session, runtimes=runtimes, resolver=RuntimeResolver())


RuntimeSyncDep = Annotated[RuntimeSync, Depends(get_runtime_sync)]
