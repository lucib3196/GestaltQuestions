"""Expose question-list searches with their declared request and response models."""

from fastapi import APIRouter, Depends, Response

from backend.api.accounts.dependencies import CurrentUser, get_current_user_id
from backend.api.collections.dependencies import CollectionManagerDep
from backend.api.collections.http_errors import collection_http_errors
from backend.api.developer.dependencies import DeveloperActorDep, DeveloperReaderDep
from backend.api.question.dependencies import QuestionTablesDep
from backend.api.resources.dependencies import begin_access_snapshot
from backend.question.tables.lists.accessible import (
    AccessibleQuestionRow,
    AccessibleQuestionSearch,
)
from backend.question.tables.lists.bookmarked import (
    BookmarkedQuestionRow,
    BookmarkedQuestionSearch,
)
from backend.question.tables.lists.in_collection import (
    CollectionQuestionRow,
    CollectionQuestionSearch,
)
from backend.question.tables.lists.owned import OwnedQuestionRow, OwnedQuestionSearch
from backend.question.tables.lists.published import (
    PublishedQuestionRow,
    PublishedQuestionSearch,
)
from backend.question.tables.lists.shared_by_me import (
    SharedByMeQuestionSearch,
    SharedByMeQuestionTableRow,
)
from backend.question.tables.lists.shared_with_me import (
    SharedWithMeQuestionSearch,
    SharedWithMeQuestionTableRow,
)
from backend.utils import convert_uuid

router = APIRouter(prefix="/tables", tags=["Question Tables"])


@router.post("/search", response_model=list[OwnedQuestionRow])
def search_my_questions(
    actor: DeveloperActorDep,
    tables: QuestionTablesDep,
    params: OwnedQuestionSearch | None = None,
) -> list[OwnedQuestionRow]:
    """Search questions owned by the signed-in developer."""
    return tables.owned(actor.id, params)


@router.post("/published/search", response_model=list[PublishedQuestionRow])
def search_published_questions(
    tables: QuestionTablesDep,
    params: PublishedQuestionSearch | None = None,
) -> list[PublishedQuestionRow]:
    """Search published questions without signing in."""
    return tables.published(params)


@router.post("/shared-by-me/search", response_model=list[SharedByMeQuestionTableRow])
def search_shared_by_me_questions(
    actor: DeveloperActorDep,
    tables: QuestionTablesDep,
    params: SharedByMeQuestionSearch | None = None,
) -> list[SharedByMeQuestionTableRow]:
    """Search questions the signed-in developer shared and can still view."""
    return tables.shared_by_me(actor.id, params)


@router.post(
    "/shared-with-me/search",
    response_model=list[SharedWithMeQuestionTableRow],
    dependencies=[Depends(get_current_user_id), Depends(begin_access_snapshot)],
)
def search_shared_with_me_questions(
    response: Response,
    actor: DeveloperActorDep,
    tables: QuestionTablesDep,
    params: SharedWithMeQuestionSearch | None = None,
) -> list[SharedWithMeQuestionTableRow]:
    """Search questions shared individually or through collections."""
    response.headers["Cache-Control"] = "private, no-store"
    return tables.shared_with_me(actor.id, params)


@router.post("/collections/search", response_model=list[CollectionQuestionRow])
def search_collection_questions(
    actor: DeveloperReaderDep,
    collections: CollectionManagerDep,
    tables: QuestionTablesDep,
    params: CollectionQuestionSearch,
) -> list[CollectionQuestionRow]:
    """Search visible questions in a collection the signed-in reader can open."""
    with collection_http_errors():
        collections.get_details(actor, params.collection_id)
    return tables.in_collection(actor.id if actor else None, params)


@router.post("/accessible/search", response_model=list[AccessibleQuestionRow])
def search_accessible_questions(
    actor: DeveloperReaderDep,
    tables: QuestionTablesDep,
    params: AccessibleQuestionSearch | None = None,
) -> list[AccessibleQuestionRow]:
    """Search every question the signed-in reader can currently view."""
    return tables.accessible(actor.id if actor else None, params)


@router.post("/bookmarked/search", response_model=list[BookmarkedQuestionRow])
def search_bookmarked_questions(
    current_user: CurrentUser,
    actor: DeveloperReaderDep,
    tables: QuestionTablesDep,
    params: BookmarkedQuestionSearch | None = None,
) -> list[BookmarkedQuestionRow]:
    """Search the signed-in account's currently visible bookmarked questions."""
    return tables.bookmarked(
        convert_uuid(current_user), actor.id if actor else None, params
    )
