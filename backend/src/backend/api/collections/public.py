"""Expose published collections without authentication."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from backend.api.collections.dependencies import CollectionManagerDep, CollectionRepoDep
from backend.api.collections.responses import collection_detail
from backend.collections.models import QuestionCollectionRead
from backend.resources.exceptions import ResourceAccessDenied, ResourceNotFound

router = APIRouter(prefix="/public/collections", tags=["Public Collections"])


@router.get("/search", response_model=list[QuestionCollectionRead])
def search_published_collections(
    repo: CollectionRepoDep,
    collection_id: UUID | None = None,
    title: str | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=0),
) -> list[QuestionCollectionRead]:
    """Search published collections and their published question IDs."""
    return [
        collection_detail(resource, collection, repo, actor_id=None)
        for resource, collection in repo.search(
            owner_id=None,
            collection_id=collection_id,
            title=title,
            offset=offset,
            limit=limit,
        )
    ]


@router.get("/{collection_id}", response_model=QuestionCollectionRead)
def get_published_collection(
    collection_id: UUID,
    manager: CollectionManagerDep,
    repo: CollectionRepoDep,
) -> QuestionCollectionRead:
    """Return a published collection and its published question IDs."""
    try:
        resource, collection = manager.get_details(None, collection_id)
    except (ResourceAccessDenied, ResourceNotFound) as exc:
        raise HTTPException(status_code=404, detail="Collection not found") from exc

    return collection_detail(resource, collection, repo, actor_id=None)
