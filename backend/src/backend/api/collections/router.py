from collections.abc import Generator, Sequence
from contextlib import contextmanager
from uuid import UUID

from fastapi import APIRouter, HTTPException

from backend.api.dependencies.users import CurrentUser
from backend.collections.exceptions import (
    QuestionCollectionError,
    QuestionCollectionNotFoundError,
)
from backend.collections.models import (
    QuestionCollection,
    QuestionCollectionCreate,
    QuestionCollectionRead,
    QuestionCollectionUpdate,
)
from backend.collections.repository.collections import CollectionRepository
from backend.resources.exceptions import ResourceAccessDenied, ResourceNotFound
from backend.resources.models import Resource, ResourceStatus
from backend.utils import convert_uuid

from .dependencies import (
    CollectionActorDep,
    CollectionBookmarkDep,
    CollectionManagerDep,
    CollectionReaderDep,
    CollectionRepoDep,
)

router = APIRouter(prefix="/collections", tags=["Collections"])


@contextmanager
def collection_http_errors() -> Generator[None]:
    """Translate collection manager errors into HTTP responses."""
    try:
        yield
    except (ResourceNotFound, QuestionCollectionNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ResourceAccessDenied as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except QuestionCollectionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def collection_detail(
    resource: Resource,
    collection: QuestionCollection,
    repo: CollectionRepository,
) -> QuestionCollectionRead:
    """Build a collection response with its linked question IDs."""
    return QuestionCollectionRead.from_collection(
        resource, collection, repo.list_question_ids(collection.id)
    )


@router.post("/", status_code=201)
def create_collection(
    payload: QuestionCollectionCreate,
    actor: CollectionActorDep,
    manager: CollectionManagerDep,
) -> QuestionCollectionRead:
    """Create a collection owned by the current developer."""
    with collection_http_errors():
        resource, collection = manager.create(actor, payload)
    return QuestionCollectionRead.from_collection(resource, collection)


@router.get("/bookmarks")
async def list_collection_bookmarks(
    current_user: CurrentUser, bookmarks: CollectionBookmarkDep
) -> Sequence[QuestionCollectionRead]:
    """List the signed-in user's published collection bookmarks."""
    with collection_http_errors():
        return await bookmarks.list_bookmarks(convert_uuid(current_user))


@router.put("/{collection_id}/bookmark")
async def add_collection_bookmark(
    collection_id: UUID, current_user: CurrentUser, bookmarks: CollectionBookmarkDep
) -> bool:
    """Bookmark a published collection for the current user."""
    with collection_http_errors():
        return await bookmarks.add_bookmark(convert_uuid(current_user), collection_id)


@router.delete("/{collection_id}/bookmark")
async def remove_collection_bookmark(
    collection_id: UUID, current_user: CurrentUser, bookmarks: CollectionBookmarkDep
) -> bool:
    """Remove the current user's bookmark for a collection."""
    with collection_http_errors():
        return await bookmarks.remove_bookmark(
            convert_uuid(current_user), collection_id
        )


@router.get("/{collection_id}")
def get_collection(
    collection_id: UUID,
    actor: CollectionReaderDep,
    manager: CollectionManagerDep,
    repo: CollectionRepoDep,
) -> QuestionCollectionRead:
    """Return a collection the current user can read."""
    with collection_http_errors():
        resource, collection = manager.get(actor, collection_id)
    return collection_detail(resource, collection, repo)


@router.patch("/{collection_id}")
def update_collection(
    collection_id: UUID,
    payload: QuestionCollectionUpdate,
    actor: CollectionActorDep,
    manager: CollectionManagerDep,
    repo: CollectionRepoDep,
) -> QuestionCollectionRead:
    """Update a collection's metadata and resource status."""
    status = (
        ResourceStatus(payload.status.value) if payload.status is not None else None
    )
    with collection_http_errors():
        resource, collection = manager.edit(
            actor, collection_id, payload, status=status
        )
    return collection_detail(resource, collection, repo)


@router.delete("/{collection_id}")
def delete_collection(
    collection_id: UUID,
    actor: CollectionActorDep,
    manager: CollectionManagerDep,
) -> bool:
    """Delete an owned collection."""
    with collection_http_errors():
        manager.delete(actor, collection_id)
    return True
