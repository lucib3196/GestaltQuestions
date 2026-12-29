"""Build collection responses using the reader's question visibility."""

from uuid import UUID

from backend.collections.models import Collection, QuestionCollectionRead
from backend.collections.repository.collections import CollectionRepository
from backend.resources import Resource


def collection_detail(
    resource: Resource,
    collection: Collection,
    repo: CollectionRepository,
    actor_id: UUID | None,
) -> QuestionCollectionRead:
    """Build a collection response with the reader's visible question IDs."""
    return QuestionCollectionRead.from_collection(
        resource, collection, repo.list_question_ids(collection.id, actor_id)
    )
