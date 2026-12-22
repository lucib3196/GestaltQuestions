"""Expose published-question search without authentication."""

from fastapi import APIRouter

from backend.api.questions.dependencies import QuestionTablesDep
from backend.question.tables.lists.published import (
    PublishedQuestionRow,
    PublishedQuestionSearch,
)

router = APIRouter(prefix="/public", tags=["Public Questions"])


@router.post("/questions/search", response_model=list[PublishedQuestionRow])
def search_published_questions(
    tables: QuestionTablesDep,
    params: PublishedQuestionSearch | None = None,
) -> list[PublishedQuestionRow]:
    """Search published questions without signing in."""
    return tables.published(params)
