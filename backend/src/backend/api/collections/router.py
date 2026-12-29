"""Expose authenticated collection operations and compose bookmark routes."""

from uuid import UUID

from fastapi import APIRouter, Query

from backend.api.developer.dependencies import DeveloperActorDep, DeveloperReaderDep
from backend.api.question.dependencies import QuestionManagerDependency
from backend.collections.models import (
    QuestionCollectionCreate,
    QuestionCollectionLink,
    QuestionCollectionRead,
    QuestionCollectionUpdate,
)

from .bookmarks import router as bookmarks_router
from .dependencies import CollectionManagerDep, CollectionRepoDep
from .http_errors import collection_http_errors
from .responses import collection_detail
from .schemas import CollectionQuestionPayload

router = APIRouter(prefix="/collections", tags=["Collections"])
router.include_router(bookmarks_router)


@router.post("/", status_code=201)
def create_collection(
    payload: QuestionCollectionCreate,
    actor: DeveloperActorDep,
    manager: CollectionManagerDep,
) -> QuestionCollectionRead:
    """Create a collection owned by the current developer."""
    with collection_http_errors():
        resource, collection = manager.create(actor, payload)
    return QuestionCollectionRead.from_collection(resource, collection)


@router.get("/")
def list_owned_collections(
    actor: DeveloperActorDep,
    repo: CollectionRepoDep,
    collection_id: UUID | None = None,
    title: str | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=0),
) -> list[QuestionCollectionRead]:
    """List or search the authenticated developer's collections."""
    return [
        collection_detail(resource, collection, repo, actor.id)
        for resource, collection in repo.search(
            owner_id=actor.id,
            collection_id=collection_id,
            title=title,
            offset=offset,
            limit=limit,
        )
    ]


@router.get("/public/search")
def search_published_collections(
    actor: DeveloperReaderDep,
    repo: CollectionRepoDep,
    collection_id: UUID | None = None,
    title: str | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=0),
) -> list[QuestionCollectionRead]:
    """Search published collections as a signed-in user."""
    return [
        collection_detail(resource, collection, repo, actor.id if actor else None)
        for resource, collection in repo.search(
            owner_id=None,
            collection_id=collection_id,
            title=title,
            offset=offset,
            limit=limit,
        )
    ]


@router.get("/{collection_id}")
def get_collection(
    collection_id: UUID,
    actor: DeveloperReaderDep,
    manager: CollectionManagerDep,
    repo: CollectionRepoDep,
) -> QuestionCollectionRead:
    """Return a collection the current user can read."""
    with collection_http_errors():
        resource, collection = manager.get_details(actor, collection_id)
    return collection_detail(resource, collection, repo, actor.id if actor else None)


@router.patch("/{collection_id}")
def update_collection(
    collection_id: UUID,
    payload: QuestionCollectionUpdate,
    actor: DeveloperActorDep,
    manager: CollectionManagerDep,
    repo: CollectionRepoDep,
) -> QuestionCollectionRead:
    """Update a collection's metadata and resource status."""
    with collection_http_errors():
        resource, collection = manager.update(actor, collection_id, payload)
    return collection_detail(resource, collection, repo, actor.id)


@router.delete("/{collection_id}")
def delete_collection(
    collection_id: UUID,
    actor: DeveloperActorDep,
    manager: CollectionManagerDep,
) -> bool:
    """Delete an owned collection."""
    with collection_http_errors():
        manager.delete(actor, collection_id)
    return True


@router.post("/{collection_id}/questions", status_code=201)
def add_question_to_collection(
    collection_id: UUID,
    payload: CollectionQuestionPayload,
    actor: DeveloperActorDep,
    manager: CollectionManagerDep,
    questions: QuestionManagerDependency,
) -> QuestionCollectionLink:
    """Add a readable question to an editable collection."""
    with collection_http_errors():
        questions.get_details(actor, payload.question_id)
        return manager.add_question(actor, collection_id, payload.question_id)


@router.delete("/{collection_id}/questions/{question_id}")
def remove_question_from_collection(
    collection_id: UUID,
    question_id: UUID,
    actor: DeveloperActorDep,
    manager: CollectionManagerDep,
) -> bool:
    """Remove a question membership from an editable collection."""
    with collection_http_errors():
        return manager.remove_question(actor, collection_id, question_id)
