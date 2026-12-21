"""Define the bookmarked-question list's input, output, and query."""

from uuid import UUID

from sqlalchemy.sql import Select
from sqlmodel import col

from backend.question.models import Question, QuestionBookmark
from backend.question.queries.visibility import QuestionVisibilityQuery
from backend.question.tables.filters import question_conditions
from backend.question.tables.projection import question_rows_statement
from backend.question.tables.schemas import (
    QuestionSearchParamsBase,
    QuestionTableRowBase,
)


class BookmarkedQuestionSearch(QuestionSearchParamsBase):
    """Filter the account's currently accessible bookmarked questions."""


class BookmarkedQuestionRow(QuestionTableRowBase):
    """Return common metadata for a bookmarked question."""


def bookmarked_questions_statement(
    user_id: UUID,
    actor_id: UUID | None,
    params: BookmarkedQuestionSearch,
    *,
    dialect: str,
) -> Select:
    """Select visible bookmarks, ordered by newest bookmark first."""
    return (
        question_rows_statement(dialect)
        .join(QuestionBookmark, col(QuestionBookmark.question_id) == col(Question.id))
        .where(
            col(QuestionBookmark.user_id) == user_id,
            col(Question.id).in_(QuestionVisibilityQuery.visible_ids(actor_id)),
            *question_conditions(params),
        )
        .order_by(col(QuestionBookmark.created_at).desc(), col(Question.id))
        .limit(params.limit)
        .offset(params.offset)
    )
