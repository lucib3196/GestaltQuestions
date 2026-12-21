"""Define the incoming-share question list's input, output, and query."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import field_validator
from sqlalchemy.sql import Select
from sqlmodel import col

from backend.question.models import Question
from backend.question.tables.filters import question_conditions
from backend.question.tables.lists.sharing import (
    SharedQuestionTableRowBase,
    share_summary,
)
from backend.question.tables.pagination import page_questions
from backend.question.tables.projection import question_rows_statement
from backend.question.tables.schemas import QuestionSearchParamsBase, normalize_list
from backend.resources import ResourceAccess


class SharedWithMeQuestionSearch(QuestionSearchParamsBase):
    """Filter questions with a direct grant to the developer."""


class SharedWithMeQuestionTableRow(SharedQuestionTableRowBase):
    """Return question metadata and details of matching incoming grants."""

    granted_by_email: str | None
    granted_to_emails: list[str]
    shared_at: datetime

    @field_validator("granted_to_emails", mode="before")
    @classmethod
    def normalize_granted_to_emails(cls, value: Any) -> list[Any] | None:
        """Parse recipient email arrays from the database."""
        return normalize_list(value)


def shared_with_me_questions_statement(
    actor_id: UUID, params: SharedWithMeQuestionSearch, *, dialect: str
) -> Select:
    """Select direct incoming shares and their matching grant metadata."""
    shares = share_summary(
        col(ResourceAccess.granted_to_id) == actor_id, dialect=dialect
    )
    stmt = (
        question_rows_statement(dialect)
        .join(shares, shares.c.resource_id == col(Question.id))
        .add_columns(
            shares.c.access_levels,
            shares.c.granted_by_email,
            shares.c.granted_to_emails,
            shares.c.shared_at,
        )
        .where(*question_conditions(params))
    )
    return page_questions(stmt, params)
