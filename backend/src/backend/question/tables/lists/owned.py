"""Define the owned-question list's input, output, and complete query."""

from uuid import UUID

from sqlalchemy.sql import Select
from sqlmodel import col

from backend.question.tables.filters import question_conditions, question_in_collection
from backend.question.tables.pagination import page_questions
from backend.question.tables.projection import question_rows_statement
from backend.question.tables.schemas import (
    QuestionSearchParamsBase,
    QuestionTableRowBase,
)
from backend.resources import Resource


class OwnedQuestionSearch(QuestionSearchParamsBase):
    """Search owned questions, optionally within a collection."""

    collection_id: UUID | None = None


class OwnedQuestionRow(QuestionTableRowBase):
    """Return the common question fields for an owned question."""


def owned_questions_statement(
    owner_id: UUID,
    params: OwnedQuestionSearch,
    *,
    dialect: str,
) -> Select:
    """Build the owned-question search with filtering and pagination."""
    stmt = question_rows_statement(dialect).where(
        col(Resource.owner_id) == owner_id,
        *question_conditions(params),
    )

    if params.collection_id is not None:
        stmt = stmt.where(question_in_collection(params.collection_id))

    return page_questions(stmt, params)
