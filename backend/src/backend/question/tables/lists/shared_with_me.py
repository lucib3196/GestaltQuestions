"""Define the incoming-share question list's input, output, and query."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import or_, select
from sqlalchemy.sql import Select
from sqlmodel import col

from backend.question.access_breakdown.schemas import CollectionPathRead
from backend.question.models import Question
from backend.question.queries.memberships import QuestionCollectionMemberships
from backend.question.tables.filters import question_conditions
from backend.question.tables.lists.sharing import (
    SharedQuestionTableRowBase,
    share_summary,
)
from backend.question.tables.pagination import page_questions
from backend.question.tables.projection import question_rows_statement
from backend.question.tables.schemas import QuestionSearchParamsBase, normalize_list
from backend.resources import AccessLevel, Resource, ResourceAccess


class SharedWithMeQuestionSearch(QuestionSearchParamsBase):
    """Filter questions shared individually or through collections."""


SharedRole = Literal[AccessLevel.VIEW, AccessLevel.EDIT, AccessLevel.FULL]


class SharedQuestionAccessRead(BaseModel):
    """Explain the caller's question role and all eligible collection paths."""

    direct: SharedRole | None
    effective: SharedRole
    source: Literal["direct", "collection"]
    paths: list[CollectionPathRead]


class IncomingQuestionRow(SharedQuestionTableRowBase):
    """Validate the page query before loading collection paths."""

    access_levels: list[SharedRole] = Field(max_length=1)
    granted_by_email: str | None
    granted_to_emails: list[str]
    shared_at: datetime | None

    @field_validator("access_levels", mode="before")
    @classmethod
    def normalize_access_levels(cls, value: Any) -> list[Any]:
        """Keep enum normalization when a missing share yields SQL NULL."""
        return super().normalize_access_levels(value) or []

    @field_validator("granted_to_emails", mode="before")
    @classmethod
    def normalize_granted_to_emails(cls, value: Any) -> list[Any]:
        """Return no recipients for a collection-only row."""
        return normalize_list(value) or []


class SharedWithMeQuestionTableRow(IncomingQuestionRow):
    """Return the page metadata with the caller's resolved permission."""

    access: SharedQuestionAccessRead


def shared_with_me_questions_statement(
    actor_id: UUID, params: SharedWithMeQuestionSearch, *, dialect: str
) -> Select:
    """Page eligible questions once, keeping individual sharing metadata."""
    shares = share_summary(
        col(ResourceAccess.granted_to_id) == actor_id, dialect=dialect
    )
    memberships = QuestionCollectionMemberships.eligible_memberships(
        actor_id
    ).subquery()
    stmt = (
        question_rows_statement(dialect)
        .outerjoin(shares, shares.c.resource_id == col(Question.id))
        .add_columns(
            shares.c.access_levels,
            shares.c.granted_by_email,
            shares.c.granted_to_emails,
            shares.c.shared_at,
        )
        .where(
            col(Resource.owner_id).is_distinct_from(actor_id),
            or_(
                shares.c.resource_id.is_not(None),
                col(Question.id).in_(select(memberships.c.question_id)),
            ),
            *question_conditions(params),
        )
    )
    return page_questions(stmt, params)
