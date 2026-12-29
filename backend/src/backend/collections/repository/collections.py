from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import or_
from sqlmodel import Session, col, select

from backend.collections.models import (
    Collection,
    QuestionCollectionLink,
    QuestionCollectionUpdate,
)
from backend.question import Question
from backend.question.queries.visibility import QuestionVisibilityQuery
from backend.repository import SQLModelRepository
from backend.resources import Resource, ResourceStatus, ResourceType


class CollectionRepository(SQLModelRepository[Collection, QuestionCollectionUpdate]):
    """Persist collections and their question memberships."""

    def __init__(self, session: Session) -> None:
        """Bind the repository to the caller's session."""
        super().__init__(session, Collection)

    def search(
        self,
        *,
        owner_id: UUID | None,
        collection_id: UUID | None,
        title: str | None,
        offset: int,
        limit: int,
    ) -> Sequence[tuple[Resource, Collection]]:
        """Search an owner's collections or the published collection catalog."""
        visibility = (
            col(Resource.owner_id) == owner_id
            if owner_id is not None
            else col(Resource.status) == ResourceStatus.PUBLISHED
        )
        stmt = (
            select(Resource, Collection)
            .join(Collection, col(Resource.id) == col(Collection.id))
            .where(col(Resource.type) == ResourceType.COLLECTION, visibility)
        )
        if collection_id is not None:
            stmt = stmt.where(col(Collection.id) == collection_id)
        if title:
            pattern = f"%{title}%"
            stmt = stmt.where(
                or_(
                    col(Collection.title).ilike(pattern),
                    col(Collection.description).ilike(pattern),
                )
            )
        stmt = (
            stmt.order_by(col(Resource.created_at).desc(), col(Collection.id))
            .offset(offset)
            .limit(limit)
        )
        return self._session.exec(stmt).all()

    def list_owned_question_collections(
        self, owner_id: UUID, question_id: UUID
    ) -> Sequence[Collection]:
        """List the owner's collections containing a question."""
        stmt = (
            select(Collection)
            .join(Resource, col(Resource.id) == col(Collection.id))
            .join(
                QuestionCollectionLink,
                col(QuestionCollectionLink.collection_id) == col(Collection.id),
            )
            .where(
                col(Resource.type) == ResourceType.COLLECTION,
                col(Resource.owner_id) == owner_id,
                col(QuestionCollectionLink.question_id) == question_id,
            )
            .order_by(col(Collection.title), col(Collection.id))
        )
        return self._session.exec(stmt).all()

    def get_question_link(
        self, collection_id: UUID, question_id: UUID
    ) -> QuestionCollectionLink | None:
        """Find the membership for a collection and question pair."""
        return self._session.get(
            QuestionCollectionLink,
            {"collection_id": collection_id, "question_id": question_id},
        )

    def add_question(
        self,
        collection_id: UUID,
        question_id: UUID,
        *,
        contributed_by_id: UUID | None = None,
    ) -> QuestionCollectionLink:
        """Stage a question membership with its optional contributor."""
        link = QuestionCollectionLink(
            collection_id=collection_id,
            question_id=question_id,
            contributed_by_id=contributed_by_id,
        )
        self._session.add(link)
        return link

    def remove_question(self, collection_id: UUID, question_id: UUID) -> bool:
        """Stage deletion of a membership and report whether it existed."""
        link = self.get_question_link(collection_id, question_id)
        if link is None:
            return False

        self._session.delete(link)
        return True

    def list_question_ids(
        self, collection_id: UUID, actor_id: UUID | None
    ) -> list[UUID]:
        """Return the linked question IDs visible to the reader."""
        stmt = select(col(QuestionCollectionLink.question_id)).where(
            col(QuestionCollectionLink.collection_id) == collection_id,
            col(QuestionCollectionLink.question_id).in_(
                QuestionVisibilityQuery.visible_ids(actor_id)
            ),
        )
        return [
            question_id
            for question_id in self._session.exec(stmt)
            if question_id is not None
        ]

    def get_questions_in_collection(
        self, collection_id: UUID, actor_id: UUID
    ) -> Sequence[Question]:
        """Return linked questions visible to the authorized developer."""
        stmt = (
            select(Question)
            .join(
                QuestionCollectionLink,
                col(QuestionCollectionLink.question_id) == col(Question.id),
            )
            .where(
                col(QuestionCollectionLink.collection_id) == collection_id,
                col(Question.id).in_(QuestionVisibilityQuery.visible_ids(actor_id)),
            )
        )
        return self._session.exec(stmt).all()

    def reconstruct_path(self, collection: Collection) -> str:
        parts: list[str] = []
        current: Collection | None = collection

        while current is not None:
            parts.append(current.title)
            if current.parent_id is None:
                break
            current = self.get(current.parent_id)

        return "->".join(reversed(parts))
