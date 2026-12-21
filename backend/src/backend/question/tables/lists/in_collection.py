"""Define the collection-question list's input, output, and query."""

from uuid import UUID

from sqlalchemy.sql import Select
from sqlmodel import col

from backend.question.models import Question
from backend.question.queries.visibility import QuestionVisibilityQuery
from backend.question.tables.filters import question_conditions, question_in_collection
from backend.question.tables.pagination import page_questions
from backend.question.tables.projection import question_rows_statement
from backend.question.tables.schemas import (
    QuestionSearchParamsBase,
    QuestionTableRowBase,
)


class CollectionQuestionSearch(QuestionSearchParamsBase):
    """Search visible questions directly linked to the specified collection."""

    collection_id: UUID


class CollectionQuestionRow(QuestionTableRowBase):
    """Return common metadata for a visible question in a collection."""


def collection_questions_statement(
    actor_id: UUID | None, params: CollectionQuestionSearch, *, dialect: str
) -> Select:
    """Select visible members after the caller has checked collection access."""
    stmt = question_rows_statement(dialect).where(
        question_in_collection(params.collection_id),
        col(Question.id).in_(QuestionVisibilityQuery.visible_ids(actor_id)),
        *question_conditions(params),
    )
    return page_questions(stmt, params)
