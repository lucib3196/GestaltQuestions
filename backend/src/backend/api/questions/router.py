import asyncio
from collections.abc import Sequence

from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel
from starlette import status

from backend.api.dependencies.users import CurrentUser, DeveloperActorDep
from backend.question import (
    QuestionCreate,
    QuestionNotFound,
    QuestionRead,
    QuestionReadError,
    QuestionUpdate,
)
from backend.shared import ID
from backend.storage import FileData, UploadFileDataConverter
from backend.utils import convert_uuid

from .dependencies import QuestionBookmarkDep, QuestionManagerDependency

router = APIRouter(prefix="/questions", tags=["Questions"])


class WriteFilePayload(BaseModel):
    """Content to write to a question file."""

    content: str


@router.get("/bookmarks", response_model=list[str])
async def list_question_bookmarks(
    current_user: CurrentUser,
    bookmarks: QuestionBookmarkDep,
) -> Sequence[str]:
    try:
        question_ids = await bookmarks.list_bookmarks(convert_uuid(current_user))
        return [str(question_id) for question_id in question_ids]
    except QuestionReadError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.put("/{question_id}/bookmark", response_model=bool)
async def add_question_bookmark(
    question_id: str,
    current_user: CurrentUser,
    bookmarks: QuestionBookmarkDep,
) -> bool:
    try:
        return await bookmarks.add_bookmark(
            convert_uuid(current_user),
            convert_uuid(question_id),
        )
    except QuestionNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    except (QuestionReadError, ValueError) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.delete("/{question_id}/bookmark", response_model=bool)
async def remove_question_bookmark(
    question_id: str,
    current_user: CurrentUser,
    bookmarks: QuestionBookmarkDep,
) -> bool:
    try:
        return await bookmarks.remove_bookmark(
            convert_uuid(current_user),
            convert_uuid(question_id),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_question(
    payload: QuestionCreate,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> QuestionRead:
    try:
        resource, question = await run_in_threadpool(manager.create, actor, payload)
        return QuestionRead.from_question(resource, question)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create question: {e}",
        ) from e


@router.get("/{question_id}")
async def get_question(
    question_id: ID,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> QuestionRead:
    try:
        resource, question = await run_in_threadpool(
            manager.get, actor, convert_uuid(question_id)
        )
        return QuestionRead.from_question(resource, question)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failed to get question: {e}",
        ) from e


@router.patch("/{question_id}")
async def update_question(
    question_id: ID,
    update: QuestionUpdate,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> QuestionRead:
    try:
        resource, question = await run_in_threadpool(
            manager.edit, actor, convert_uuid(question_id), update
        )
        return QuestionRead.from_question(resource, question)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to update question: {e}",
        ) from e


@router.delete("/{question_id}")
async def delete_question(
    question_id: ID,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> bool:
    try:
        await run_in_threadpool(manager.delete, actor, convert_uuid(question_id))
        return True
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to delete question: {e}",
        ) from e


@router.get("/{question_id}/files")
async def get_question_files(
    question_id: ID,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> Sequence[str]:
    try:
        return await manager.list_files(actor, convert_uuid(question_id))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to list question files: {e}",
        ) from e


@router.get("/{question_id}/filedata")
async def get_question_filedata(
    question_id: ID,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> Sequence[FileData]:
    try:
        return await manager.read_all_files(actor, convert_uuid(question_id))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to list question files: {e}",
        ) from e


@router.post("/{question_id}/files", status_code=status.HTTP_201_CREATED)
async def upload_files(
    question_id: ID,
    files: list[UploadFile],
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> list[str]:
    try:
        converter = UploadFileDataConverter()
        file_data = await asyncio.gather(
            *[converter.convert_to_filedata(file) for file in files]
        )
        return await manager.upload_files(actor, convert_uuid(question_id), file_data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to upload question files: {e}",
        ) from e


@router.get("/{question_id}/files/{filename}")
async def read_file(
    question_id: ID,
    filename: str,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> bytes | None:
    try:
        return await manager.read_file(actor, convert_uuid(question_id), filename)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Failed to read question file: {e}",
        ) from e


@router.put("/{question_id}/files/{filename}")
async def write_file(
    question_id: ID,
    filename: str,
    data: WriteFilePayload,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> str:
    try:
        return await manager.write_file(
            actor, convert_uuid(question_id), filename, data.content
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to write question file: {e}",
        ) from e


@router.delete("/{question_id}/files/{filename}")
async def delete_file(
    question_id: ID,
    filename: str,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
) -> None:
    try:
        await manager.delete_file(actor, convert_uuid(question_id), filename)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to delete question file: {e}",
        ) from e
