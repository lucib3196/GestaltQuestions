"""Manage the signed-in account's collection bookmarks."""

from collections.abc import Sequence
from uuid import UUID

from fastapi import APIRouter

from backend.api.accounts.dependencies import CurrentUser
from backend.api.collections.dependencies import CollectionBookmarkDep
from backend.api.collections.http_errors import collection_http_errors
from backend.api.developer.dependencies import DeveloperReaderDep
from backend.collections.models import QuestionCollectionRead
from backend.utils import convert_uuid

router = APIRouter()


@router.get("/bookmarks")
async def list_collection_bookmarks(
    current_user: CurrentUser,
    actor: DeveloperReaderDep,
    bookmarks: CollectionBookmarkDep,
) -> Sequence[QuestionCollectionRead]:
    """List the signed-in user's published collection bookmarks."""
    with collection_http_errors():
        return await bookmarks.list_bookmarks(
            convert_uuid(current_user), actor_id=actor.id if actor else None
        )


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
