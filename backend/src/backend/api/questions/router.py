import asyncio
from collections.abc import Sequence

from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel
from starlette import status

from backend.api.dependencies.core import SessionDep
from backend.api.dependencies.users import CurrentUser
from backend.api.developer.dependencies.profiles import DeveloperProfileDependency
from backend.question import (
    QuestionCreate,
    QuestionNotFound,
    QuestionRead,
    QuestionReadError,
    QuestionUpdate,
)
from backend.question.services import QuestionBookmarkService
from backend.shared import ID
from backend.storage import FileData, UploadFileDataConverter
from backend.utils import convert_uuid

from .dependencies import QuestionManagerDependency

router = APIRouter(prefix="/questions", tags=["Questions"])


class WriteFilePayload(BaseModel):
    """Content to write to a question file."""

    content: str


@router.get("/bookmarks", response_model=list[str])
async def list_question_bookmarks(
    current_user: CurrentUser,
    session: SessionDep,
) -> Sequence[str]:
    try:
        question_ids = await QuestionBookmarkService(session).list_bookmarks(
            convert_uuid(current_user)
        )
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
    session: SessionDep,
) -> bool:
    try:
        return await QuestionBookmarkService(session).add_bookmark(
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
    session: SessionDep,
) -> bool:
    try:
        return await QuestionBookmarkService(session).remove_bookmark(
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
    current_user: CurrentUser,
    profiles: DeveloperProfileDependency,
    manager: QuestionManagerDependency,
) -> QuestionRead:
    try:
        actor = await profiles.get_profile(current_user)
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
    current_user: CurrentUser,
    profiles: DeveloperProfileDependency,
    manager: QuestionManagerDependency,
) -> QuestionRead:
    try:
        actor = await profiles.get_profile(current_user)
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
    current_user: CurrentUser,
    profiles: DeveloperProfileDependency,
    manager: QuestionManagerDependency,
) -> QuestionRead:
    try:
        actor = await profiles.get_profile(current_user)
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
    current_user: CurrentUser,
    profiles: DeveloperProfileDependency,
    manager: QuestionManagerDependency,
) -> bool:
    try:
        actor = await profiles.get_profile(current_user)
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
    current_user: CurrentUser,
    profiles: DeveloperProfileDependency,
    manager: QuestionManagerDependency,
) -> Sequence[str]:
    try:
        actor = await profiles.get_profile(current_user)
        return await manager.list_files(actor, convert_uuid(question_id))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to list question files: {e}",
        ) from e


@router.get("/{question_id}/filedata")
async def get_question_filedata(
    question_id: ID,
    current_user: CurrentUser,
    profiles: DeveloperProfileDependency,
    manager: QuestionManagerDependency,
) -> Sequence[FileData]:
    try:
        actor = await profiles.get_profile(current_user)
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
    current_user: CurrentUser,
    profiles: DeveloperProfileDependency,
    manager: QuestionManagerDependency,
) -> list[str]:
    try:
        actor = await profiles.get_profile(current_user)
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
    current_user: CurrentUser,
    profiles: DeveloperProfileDependency,
    manager: QuestionManagerDependency,
) -> bytes | None:
    try:
        actor = await profiles.get_profile(current_user)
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
    current_user: CurrentUser,
    profiles: DeveloperProfileDependency,
    manager: QuestionManagerDependency,
) -> str:
    try:
        actor = await profiles.get_profile(current_user)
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
    current_user: CurrentUser,
    profiles: DeveloperProfileDependency,
    manager: QuestionManagerDependency,
) -> None:
    try:
        actor = await profiles.get_profile(current_user)
        await manager.delete_file(actor, convert_uuid(question_id), filename)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to delete question file: {e}",
        ) from e
