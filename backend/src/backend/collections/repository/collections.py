from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, col, select

from backend.collections.models import (
    QuestionCollection,
    QuestionCollectionLink,
    QuestionCollectionRead,
    QuestionCollectionUpdate,
)
from backend.question import Question
from backend.question.models import Question
from backend.repository import SQLModelRepository


class CollectionRepository(
    SQLModelRepository[QuestionCollection, QuestionCollectionUpdate]
):
    def __init__(self, session: Session) -> None:
        super().__init__(session, QuestionCollection)

    def get_questions_in_collection(self, collection_id: UUID) -> Sequence[Question]:
        try:
            stmt = (
                select(Question)
                .join(
                    QuestionCollectionLink,
                    col(QuestionCollectionLink.question_id == Question.id),
                )
                .where(QuestionCollectionLink.collection_id == collection_id)
            )
            return self._session.exec(stmt).all()
        except SQLAlchemyError as e:
            raise Exception(f"Failed to fetch {e}") from e

    def to_read(self, collection_id: UUID):
        collection = self.get(collection_id)
        if not collection:
            raise ValueError("Failed to get collection")
        questions = self.get_questions_in_collection(collection)
        question_ids = [q.id for q in questions if q.id is not None]
        return QuestionCollectionRead.from_collection(
            collection=collection,
            question_ids=question_ids,
        )
