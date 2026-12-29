"""Apply the ordering and pagination shared by question lists."""

from sqlalchemy.sql import Select
from sqlmodel import col

from backend.question.models import Question
from backend.question.tables.schemas import QuestionSearchParamsBase
from backend.resources import Resource


def page_questions(stmt: Select, params: QuestionSearchParamsBase) -> Select:
    """Order by latest resource update with stable page boundaries."""
    return (
        stmt.order_by(
            col(Resource.updated_at).desc().nulls_last(),
            col(Resource.created_at).desc(),
            col(Question.id),
        )
        .limit(params.limit)
        .offset(params.offset)
    )
