from collections.abc import Sequence
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from starlette import status

from backend.api.dependencies.users import CurrentUser
from backend.authorization.exceptions import AccessPolicyDenied
from backend.authorization.profiles.exceptions import ProfileNotSet
from backend.collections.models import QuestionCollectionMembership
from backend.question import (
    QuestionFilter,
    QuestionNotFound,
    QuestionRead,
)
from backend.shared import ID

router = APIRouter(
    prefix="/questions",
    tags=["Questions"],
)


class WriteFilePayload(BaseModel):
    content: str


@router.post("/filter")
async def filter(
    current_user: CurrentUser,
    filter: QuestionFilter,
    dev_q_manager: DevQManager,
) -> Sequence[QuestionRead]:
    try:
        return await dev_q_manager.filter_questions(current_user, filter)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to delete question file: {e}",
        ) from e


@router.get(
    "/{question_id}/collections",
    response_model=list[QuestionCollectionMembership],
)
async def get_owned_question_collections(
    question_id: UUID,
    current_user: CurrentUser,
    dev_q_manager: DevQManager,
    collections: DevCollectionManager,
) -> list[QuestionCollectionMembership]:
    try:
        await dev_q_manager.get_question(current_user, question_id)
        return await collections.list_owned_question_collections(
            current_user, question_id
        )
    except (
        AccessPolicyDenied,
        ProfileNotSet,
        QuestionAccessDenied,
        QuestionNotFound,
        ResourceAccessValidationError,
    ) as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found",
        ) from e


@router.post("/{question_id}/copy", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def copy_question(
    question_id: ID,  # noqa: ARG001
    current_user: CurrentUser,  # noqa: ARG001
) -> None:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Question copying is temporarily unavailable",
    )
