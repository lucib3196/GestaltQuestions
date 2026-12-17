from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from starlette import status

from backend.api.collections.dependencies import CollectionManagerDep
from backend.api.collections.http_errors import collection_http_errors
from backend.api.dependencies.core import SessionDep
from backend.api.dependencies.users import DeveloperActorDep, DeveloperReaderDep
from backend.question.tables import QuestionTables
from backend.question.tables.schemas import (
    PublishedQuestionRow,
    PublishedQuestionSearch,
    QuestionSearchParams,
    QuestionTableRowBase,
    SharedByMeQuestionTableRow,
    SharedWithMeQuestionTableRow,
)

router = APIRouter(prefix="/tables", tags=["Question Tables"])


def get_question_tables(session: SessionDep) -> QuestionTables:
    """Build the question table service for this request."""
    return QuestionTables(session)


QuestionTablesDep = Annotated[QuestionTables, Depends(get_question_tables)]


@router.post("/search", response_model=list[QuestionTableRowBase])
def search_my_questions(
    actor: DeveloperActorDep,
    tables: QuestionTablesDep,
    params: QuestionSearchParams | None = None,
) -> Sequence[QuestionTableRowBase]:
    """Search questions owned by the signed-in developer."""
    return tables.owned(actor.id, params)


@router.post("/published/search", response_model=list[PublishedQuestionRow])
def search_published_questions(
    tables: QuestionTablesDep,
    params: PublishedQuestionSearch | None = None,
) -> Sequence[PublishedQuestionRow]:
    """Search published questions without signing in."""
    return tables.published(params)


@router.post("/shared-by-me/search", response_model=list[SharedByMeQuestionTableRow])
def search_shared_by_me_questions(
    actor: DeveloperActorDep,
    tables: QuestionTablesDep,
    params: QuestionSearchParams | None = None,
) -> Sequence[SharedByMeQuestionTableRow]:
    """Search questions the signed-in developer has granted access to."""
    return tables.shared_by_me(actor.id, params)


@router.post(
    "/shared-with-me/search", response_model=list[SharedWithMeQuestionTableRow]
)
def search_shared_with_me_questions(
    actor: DeveloperActorDep,
    tables: QuestionTablesDep,
    params: QuestionSearchParams | None = None,
) -> Sequence[SharedWithMeQuestionTableRow]:
    """Search questions directly shared with the signed-in developer."""
    return tables.shared_with_me(actor.id, params)


@router.post("/collections/search", response_model=list[QuestionTableRowBase])
def search_collection_questions(
    actor: DeveloperReaderDep,
    collections: CollectionManagerDep,
    tables: QuestionTablesDep,
    params: QuestionSearchParams,
) -> Sequence[QuestionTableRowBase]:
    """Search questions the reader can view in a readable collection."""
    if params.collection_id is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="collection_id is required",
        )
    with collection_http_errors():
        collections.get_details(actor, params.collection_id)
    return tables.in_collection(
        collection_id=params.collection_id,
        actor_id=actor.id if actor else None,
        params=params,
    )
