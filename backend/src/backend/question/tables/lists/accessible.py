"""Define the accessible-question list's input, output, and query."""

from uuid import UUID

from sqlalchemy.sql import Select
from sqlmodel import col

from backend.question.models import Question
from backend.question.queries.visibility import QuestionVisibilityQuery
from backend.question.tables.filters import question_conditions
from backend.question.tables.pagination import page_questions
from backend.question.tables.projection import question_rows_statement
from backend.question.tables.schemas import (
    QuestionSearchParamsBase,
    QuestionTableRowBase,
)


class AccessibleQuestionSearch(QuestionSearchParamsBase):
    """Filter questions the reader can access."""


class AccessibleQuestionRow(QuestionTableRowBase):
    """Return common metadata for an accessible question."""


def accessible_questions_statement(
    actor_id: UUID | None, params: AccessibleQuestionSearch, *, dialect: str
) -> Select:
    """Select published, owned, directly shared, or inherited questions."""
    stmt = question_rows_statement(dialect).where(
        col(Question.id).in_(QuestionVisibilityQuery.visible_ids(actor_id)),
        *question_conditions(params),
    )
    return page_questions(stmt, params)
