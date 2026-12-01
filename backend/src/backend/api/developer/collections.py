from collections.abc import Sequence
from uuid import UUID

from backend.question.collections import (
    QuestionAlreadyInCollectionError,
    QuestionCollection,
    QuestionCollectionError,
    QuestionCollectionLink,
    QuestionCollectionNotFoundError,
)
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from starlette import status

from backend.api.dependencies import QuestionManagerDependency, SessionDep
from backend.api.dependencies.users import CurrentUser
from backend.authorization import AccessLevel
from backend.collections.bookmarks import CollectionBookmarkService
from backend.collections.models import QuestionCollectionRead
from backend.developer.exceptions import DeveloperAccessDenied
from backend.developer.model import DeveloperProfile
from backend.question import Question
from backend.shared import ID
from backend.utils import convert_uuid

from .dependencies import (
    DevCollectionManager,
    DeveloperProfileDependency,
    QuestionSharingDependency,
)

router = APIRouter(
    prefix="/collections",
    tags=["Collections"],
)


class CollectionQuestionPayload(BaseModel):
    question_id: str | UUID


@router.get(
    "/",
    status_code=status.HTTP_200_OK,
)
async def get_collections(
    current_user: CurrentUser,
    collections: DevCollectionManager,
    offset: int | None = None,
    limit: int | None = 10,
) -> Sequence[QuestionCollection] | Sequence[QuestionCollectionRead]:
    try:
        return await collections.list_collections_from_owner(
            current_user, offset, limit
        )
    except DeveloperAccessDenied as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
    except QuestionCollectionError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.get(
    "/search",
    response_model=list[QuestionCollectionRead],
    status_code=status.HTTP_200_OK,
)
async def search_collections(
    current_user: CurrentUser,
    collections: DevCollectionManager,
    collection_id: ID | None = None,
    title: str | None = None,
    offset: int | None = None,
    limit: int | None = 10,
) -> Sequence[QuestionCollectionRead] | Sequence[QuestionCollection]:
    try:
        return await collections.search_collections(
            current_user,
            collection_id=collection_id,
            title=title,
            offset=offset,
            limit=limit,
        )
    except DeveloperAccessDenied as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
    except QuestionCollectionError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.get(
    "/public/search",
    response_model=list[QuestionCollectionRead],
    status_code=status.HTTP_200_OK,
)
async def search_published_collections(
    current_user: CurrentUser,
    collections: DevCollectionManager,
    title: str | None = None,
    offset: int | None = None,
    limit: int | None = 10,
) -> Sequence[QuestionCollectionRead]:
    try:
        return await collections.search_published_collections(
            title=title,
            offset=offset,
            limit=limit,
        )
    except QuestionCollectionError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.get(
    "/bookmarks",
    response_model=list[QuestionCollectionRead],
    status_code=status.HTTP_200_OK,
)
async def list_collection_bookmarks(
    current_user: CurrentUser,
    session: SessionDep,
) -> Sequence[QuestionCollectionRead]:
    try:
        return await CollectionBookmarkService(session).list_bookmarks(
            convert_uuid(current_user)
        )
    except QuestionCollectionError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.put(
    "/{collection_id}/bookmark",
    response_model=bool,
    status_code=status.HTTP_200_OK,
)
async def add_collection_bookmark(
    collection_id: UUID,
    current_user: CurrentUser,
    session: SessionDep,
) -> bool:
    try:
        return await CollectionBookmarkService(session).add_bookmark(
            convert_uuid(current_user), collection_id
        )
    except QuestionCollectionNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    except QuestionCollectionError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.delete(
    "/{collection_id}/bookmark",
    response_model=bool,
    status_code=status.HTTP_200_OK,
)
async def remove_collection_bookmark(
    collection_id: UUID,
    current_user: CurrentUser,
    session: SessionDep,
) -> bool:
    try:
        return await CollectionBookmarkService(session).remove_bookmark(
            convert_uuid(current_user), collection_id
        )
    except QuestionCollectionError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.post(
    "/{collection_id}/questions",
    response_model=QuestionCollectionLink,
    status_code=status.HTTP_201_CREATED,
)
async def add_question_to_collection(
    collection_id: ID,
    current_user: CurrentUser,
    collections: DevCollectionManager,
    questions: QuestionManagerDependency,
    profiles: DeveloperProfileDependency,
    question_sharing: QuestionSharingDependency,
    session: SessionDep,
    payload: CollectionQuestionPayload,
) -> QuestionCollectionLink:
    try:
        question_id = UUID(str(payload.question_id))
        collection = await collections.get_collection(current_user, collection_id)
        question = questions.get_record(question_id)
        profile = await profiles.get_profile(current_user)
        collection_owner = (
            session.get(DeveloperProfile, collection.owner_id)
            if collection.owner_id is not None
            else None
        )

        link = await collections.add_question(
            current_user,
            collection_id,
            question_id,
        )

        if (
            question.created_by_id == profile.id
            and collection_owner is not None
            and collection_owner.id != profile.id
        ):
            await question_sharing.update_user_access(
                current_user,
                collection_owner,
                question_id,
                AccessLevel.FULL,
            )

        return link
    except DeveloperAccessDenied as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
    except QuestionCollectionNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    except QuestionAlreadyInCollectionError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
    except QuestionCollectionError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.get(
    "/{collection_id}/questions",
    response_model=list[Question],
)
async def get_collection_questions(
    collection_id: ID,
    current_user: CurrentUser,
    collections: DevCollectionManager,
) -> Sequence[Question]:
    try:
        return await collections.get_questions_in_collection(
            current_user, collection_id
        )
    except DeveloperAccessDenied as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
    except QuestionCollectionNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    except QuestionCollectionError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.delete("/{collection_id}/questions/{question_id}", response_model=bool)
async def remove_question_from_collection(
    collection_id: ID,
    question_id: ID,
    current_user: CurrentUser,
    collections: DevCollectionManager,
) -> bool | None:
    try:
        return await collections.remove_question(
            current_user,
            collection_id,
            question_id,
        )
    except DeveloperAccessDenied as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
    except QuestionCollectionNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    except QuestionCollectionError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
