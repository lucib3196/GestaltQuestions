"""Define the published-question list's input, output, and query."""

from uuid import UUID

from sqlalchemy.sql import Select
from sqlmodel import col

from backend.accounts import ValidInstitutions
from backend.accounts.model import Institution, User
from backend.developer.model import DeveloperProfile
from backend.question.tables.filters import question_conditions
from backend.question.tables.pagination import page_questions
from backend.question.tables.projection import question_rows_statement
from backend.question.tables.schemas import (
    QuestionSearchParamsBase,
    QuestionTableRowBase,
)
from backend.resources import Resource, ResourceStatus


class PublishedQuestionSearch(QuestionSearchParamsBase):
    """Search published questions by metadata and available owner details."""

    institution: ValidInstitutions | None = None
    created_by_email: str | None = None


class PublishedQuestionRow(QuestionTableRowBase):
    """Return published question metadata with available owner details."""

    created_by_email: str | None
    user_id: UUID | str | None
    institution: str | None


def published_questions_statement(
    params: PublishedQuestionSearch, *, dialect: str
) -> Select:
    """Select published questions and their available owner information."""
    stmt = (
        question_rows_statement(dialect)
        .outerjoin(DeveloperProfile, col(DeveloperProfile.id) == col(Resource.owner_id))
        .outerjoin(User, col(User.id) == col(DeveloperProfile.user_id))
        .outerjoin(Institution, col(Institution.id) == col(User.institution_id))
        .add_columns(
            col(User.email).label("created_by_email"),
            col(User.id).label("user_id"),
            col(Institution.name).label("institution"),
        )
        .where(
            col(Resource.status) == ResourceStatus.PUBLISHED,
            *question_conditions(params),
        )
    )
    if params.institution is not None:
        stmt = stmt.where(col(Institution.name) == params.institution)
    email = (params.created_by_email or "").strip()
    if email:
        stmt = stmt.where(col(User.email).ilike(f"%{email}%"))
    return page_questions(stmt, params)
