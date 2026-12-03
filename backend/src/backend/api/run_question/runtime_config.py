from uuid import UUID

from fastapi import APIRouter, HTTPException
from starlette import status

from backend.api.deps import (
    QuestionRuntimeRepositoryDependency,
    QuestionRuntimeSyncDependency,
)
from backend.api.questions.dependencies import (
    QuestionManagerDependency,
    QuestionRepositoryDependency,
)
from backend.question_runtime.schema import QuestionRuntimeCreate, QuestionRuntimeRead
from backend.utils import convert_uuid

router = APIRouter(
    prefix="/questions/{qid}/runtimes",
    tags=["Questions", "Runtime Config"],
)


@router.get("/", response_model=list[QuestionRuntimeRead])
async def list_runtimes(
    qid: UUID | str, runtime_db: QuestionRuntimeRepositoryDependency
):
    return await runtime_db.list_question_runtimes(qid)


@router.post("/", response_model=QuestionRuntimeRead)
async def create_runtime(
    qid: UUID | str,
    payload: QuestionRuntimeCreate,
    runtime_db: QuestionRuntimeRepositoryDependency,
):
    return await runtime_db.create(qid, payload)


@router.post("/sync-from-files", response_model=list[QuestionRuntimeRead])
async def sync_from_files(
    qid: UUID | str,
    qm: QuestionManagerDependency,
    sync: QuestionRuntimeSyncDependency,
    repository: QuestionRepositoryDependency,
):
    question = repository.get(convert_uuid(qid))
    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Question {qid} does not exist",
        )

    # Get the question files and prepare
    question_files = await qm.storage.read_all_files(question)
    # logger.info("Question Files", question_files)
    return await sync.sync_from_files(qid, question_files)
