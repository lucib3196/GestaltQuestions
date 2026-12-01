from collections.abc import Sequence
from uuid import UUID

from sqlmodel import Session, col, select

from backend.collections.models import (
    QuestionCollection,
    QuestionCollectionLink,
    QuestionCollectionUpdate,
)
from backend.question import Question
from backend.repository import SQLModelRepository


class CollectionRepository(
    SQLModelRepository[QuestionCollection, QuestionCollectionUpdate]
):
    """Persist collections and their question memberships."""

    def __init__(self, session: Session) -> None:
        """Bind the repository to the caller's session."""
        super().__init__(session, QuestionCollection)

    def add_question(
        self, collection_id: UUID, question_id: UUID
    ) -> QuestionCollectionLink:
        """Stage a question membership for insertion."""
        link = QuestionCollectionLink(
            collection_id=collection_id,
            question_id=question_id,
        )
        self._session.add(link)
        return link

    def remove_question(self, collection_id: UUID, question_id: UUID) -> bool:
        """Stage deletion of a membership and report whether it existed."""
        link = self._session.get(
            QuestionCollectionLink,
            {"collection_id": collection_id, "question_id": question_id},
        )
        if link is None:
            return False

        self._session.delete(link)
        return True

    def list_question_ids(self, collection_id: UUID) -> list[UUID]:
        """Return the IDs of questions linked to the collection."""
        stmt = select(col(QuestionCollectionLink.question_id)).where(
            col(QuestionCollectionLink.collection_id) == collection_id
        )
        return [
            question_id
            for question_id in self._session.exec(stmt)
            if question_id is not None
        ]

    def get_questions_in_collection(self, collection_id: UUID) -> Sequence[Question]:
        """Return the questions linked to a collection."""
        stmt = (
            select(Question)
            .join(
                QuestionCollectionLink,
                col(QuestionCollectionLink.question_id) == col(Question.id),
            )
            .where(col(QuestionCollectionLink.collection_id) == collection_id)
        )
        return self._session.exec(stmt).all()

    def reconstruct_path(self, collection: QuestionCollection) -> str:
        parts: list[str] = []
        current: QuestionCollection | None = collection

        while current is not None:
            parts.append(current.title)
            if current.parent_id is None:
                break
            current = self.get_collection(current.parent_id)

        return "->".join(reversed(parts))
