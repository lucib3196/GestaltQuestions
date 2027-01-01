import asyncio
import re
from collections.abc import Sequence
from typing import Annotated
from unicodedata import normalize
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from starlette import status

from backend.api.accounts.dependencies import CurrentUser
from backend.api.collections.dependencies import CollectionRepoDep
from backend.api.developer.dependencies import DeveloperActorDep, DeveloperReaderDep
from backend.api.question.schema import WriteFilePayload
from backend.collections.models import QuestionCollectionMembership
from backend.question import (
    QuestionCreate,
    QuestionNotFound,
    QuestionRead,
    QuestionReadError,
    QuestionUpdate,
)
from backend.question.manager.authorizer import QuestionAction
from backend.question.models import Question
from backend.resources import ResourceStatus
from backend.resources.exceptions import ResourceAccessDenied, ResourceNotFound
from backend.shared import ID
from backend.storage import FilePayload, UploadFileDataConverter, download_zip
from backend.utils import convert_uuid

from .access import router as access_router
from .dependencies import (
    QuestionAuthorizerDep,
    QuestionBookmarkDep,
    QuestionDownloadDep,
    QuestionImporterDependency,
    QuestionManagerDependency,
    require_question_download,
)
from .tables import router as tables_router

router = APIRouter(prefix="/questions", tags=["Questions"])
router.include_router(tables_router)
router.include_router(access_router)
download_router = APIRouter(tags=["Export"])
import_router = APIRouter(tags=["Import"])


@router.get("/bookmarks", response_model=list[str])
async def list_question_bookmarks(
    current_user: CurrentUser,
    actor: DeveloperReaderDep,
    bookmarks: QuestionBookmarkDep,
) -> Sequence[str]:
    """List the account's bookmarks that the reader can still open."""
    try:
        question_ids = await bookmarks.list_bookmarks(
            convert_uuid(current_user), actor_id=actor.id if actor else None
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
    actor: DeveloperReaderDep,
    bookmarks: QuestionBookmarkDep,
) -> bool:
    """Bookmark a question visible to the signed-in reader."""
    try:
        return await bookmarks.add_bookmark(
            convert_uuid(current_user),
            convert_uuid(question_id),
            actor_id=actor.id if actor else None,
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
        _, question = await run_in_threadpool(manager.create, actor, payload)
        return QuestionRead.from_question(question)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create question: {e}",
        ) from e


@router.get("/{question_id}")
async def get_question(
    question_id: ID,
    actor: DeveloperReaderDep,
    manager: QuestionManagerDependency,
    authorizer: QuestionAuthorizerDep,
) -> QuestionRead:
    try:
        resource, question = await run_in_threadpool(
            manager.get_details, actor, convert_uuid(question_id)
        )
        result = QuestionRead.from_question(question)
        if actor is None or not await run_in_threadpool(
            authorizer.allows, actor, resource.id, QuestionAction.READ_FILE
        ):
            result.storage_path = None
        return result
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
        _, question = await run_in_threadpool(
            manager.update, actor, convert_uuid(question_id), update
        )
        return QuestionRead.from_question(question)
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


@router.get("/{question_id}/collections")
def list_owned_question_collections(
    question_id: UUID,
    actor: DeveloperActorDep,
    manager: QuestionManagerDependency,
    collections: CollectionRepoDep,
) -> list[QuestionCollectionMembership]:
    """List the developer's collections containing a readable question."""
    try:
        manager.get_details(actor, question_id)
    except (ResourceAccessDenied, ResourceNotFound) as exc:
        raise HTTPException(status_code=404, detail="Question not found") from exc

    return [
        QuestionCollectionMembership.model_validate(collection)
        for collection in collections.list_owned_question_collections(
            actor.id, question_id
        )
    ]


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
) -> Sequence[FilePayload]:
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


QuestionDownloadId = Annotated[UUID, Depends(require_question_download)]


def _question_zip_filename(title: str, question_id: UUID) -> str:
    """Build a camelCase ZIP filename with a question ID fallback."""
    ascii_title = normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
    words = re.findall(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|[0-9]+", ascii_title)
    stem = "".join(word.capitalize() for word in words)
    if not stem:
        return f"untitledQuestion{question_id.hex[:5]}.zip"
    return f"{stem[:1].lower()}{stem[1:100]}.zip"


@download_router.post("/{question_id}/download")
async def download_question_as_zip(
    question_id: QuestionDownloadId,
    downloader: QuestionDownloadDep,
) -> Response:
    """Download a question archive and its metadata."""
    payload = await downloader.download(question_id)
    return _attachment_response(
        download_zip(payload.files, folder_name=payload.folder_name),
        "application/zip",
        _question_zip_filename(payload.folder_name, question_id),
    )


@download_router.post("/{question_id}/{filename}/download")
async def download_question_file(
    question_id: QuestionDownloadId,
    filename: str,
    downloader: QuestionDownloadDep,
) -> Response:
    """Download a single file from the question."""
    content = await downloader.download_file(question_id, filename)
    return _attachment_response(content, "application/octet-stream", filename)


def _attachment_response(
    content: bytes | bytearray, media_type: str, filename: str
) -> Response:
    """Return a binary attachment with an ASCII fallback for its filename."""
    fallback = re.sub(r'[^ -~]|["\\/]', "_", filename)
    disposition = f'attachment; filename="{fallback}"'
    if fallback != filename:
        disposition += f"; filename*=UTF-8''{quote(filename, safe='')}"
    return Response(
        content=bytes(content),
        media_type=media_type,
        headers={"Content-Disposition": disposition},
    )


@router.post("/zip", status_code=status.HTTP_201_CREATED)
async def import_zip_question(
    actor: DeveloperActorDep,
    importer: QuestionImporterDependency,
    file: UploadFile,
    question_status: ResourceStatus | None = ResourceStatus.DRAFT,
) -> Question:
    try:
        filename = file.filename or ""
        if not filename.endswith(".zip"):
            raise ValueError("Expected a .zip file")

        content = await file.read()
        if not content:
            raise ValueError("Zip file is empty")

        return await importer.import_zip_question(
            user_id=actor.id,
            content=content,
            status=question_status,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to import zip question: {e}",
        ) from e


router.include_router(download_router)
router.include_router(import_router)
