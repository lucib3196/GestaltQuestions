"""Define the outgoing-share question list's input, output, and query."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import field_validator
from sqlalchemy.sql import Select
from sqlmodel import col

from backend.question.models import Question
from backend.question.queries.visibility import QuestionVisibilityQuery
from backend.question.tables.filters import question_conditions
from backend.question.tables.lists.sharing import (
    SharedQuestionTableRowBase,
    share_summary,
)
from backend.question.tables.pagination import page_questions
from backend.question.tables.projection import question_rows_statement
from backend.question.tables.schemas import QuestionSearchParamsBase, normalize_list
from backend.resources import ResourceAccess


class SharedByMeQuestionSearch(QuestionSearchParamsBase):
    """Filter questions the developer shared and can still view."""


class SharedByMeQuestionTableRow(SharedQuestionTableRowBase):
    """Return question metadata and details of matching outgoing grants."""

    granted_by_email: str | None
    granted_to_emails: list[str | None]
    member_ids: list[UUID | None]
    shared_at: datetime | None

    @field_validator("granted_to_emails", "member_ids", mode="before")
    @classmethod
    def normalize_shared_arrays(cls, value: Any) -> list[Any] | None:
        """Parse recipient email and account ID arrays from the database."""
        return normalize_list(value)


def shared_by_me_questions_statement(
    actor_id: UUID, params: SharedByMeQuestionSearch, *, dialect: str
) -> Select:
    """Select visible outgoing shares and the grants made by this developer."""
    shares = share_summary(
        col(ResourceAccess.granted_by_id) == actor_id, dialect=dialect
    )
    stmt = (
        question_rows_statement(dialect)
        .join(shares, shares.c.resource_id == col(Question.id))
        .add_columns(
            shares.c.access_levels,
            shares.c.granted_by_email,
            shares.c.granted_to_emails,
            shares.c.shared_at,
            shares.c.member_ids,
        )
        .where(
            col(Question.id).in_(QuestionVisibilityQuery.visible_ids(actor_id)),
            *question_conditions(params),
        )
    )
    return page_questions(stmt, params)
