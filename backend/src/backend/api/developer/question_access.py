from collections.abc import Sequence
from uuid import UUID

from backend.question.access.schema import (
    QuestionAccessDetailRead,
    QuestionAccessRead,
    ShareQuestionAccessPayload,
    ShareQuestionBatchResult,
    ShareQuestionFailure,
    ShareQuestionsWithUsersPayload,
    UpdateQuestionAccessPayload,
)
from fastapi import APIRouter, HTTPException
from starlette import status

from backend.api.dependencies.users import CurrentUser
from backend.authorization import AccessPolicyError, ResourceAccessRevokeResult
from backend.resources.models import ResourceAccess
from backend.shared import ID

from .dependencies import QuestionAccessDependency, QuestionSharingDependency

router = APIRouter(
    prefix="/question-access",
    tags=["Question Access"],
)


@router.get("/shared-with-me", response_model=list[QuestionAccessRead])
async def get_shared_with_me(
    current_user: CurrentUser, question_sharing: QuestionSharingDependency
) -> Sequence[ResourceAccess]:
    try:
        return await question_sharing.list_shared_with_me(current_user)
    except AccessPolicyError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get question access",
        ) from e


@router.get("/{qid}/access-details")
async def list_question_access_details(
    current_user: CurrentUser, question_access: QuestionAccessDependency, qid: ID
) -> Sequence[QuestionAccessDetailRead]:
    try:
        return await question_access.list_resource_access_details(
            qid, owner=current_user
        )
    except AccessPolicyError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get question access",
        ) from e


@router.get("/shared-by-me", response_model=list[QuestionAccessRead])
async def get_shared_by_me(
    current_user: CurrentUser, question_sharing: QuestionSharingDependency
) -> Sequence[ResourceAccess]:
    try:
        return await question_sharing.list_shared_by_me(current_user)
    except AccessPolicyError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get question access",
        ) from e


@router.get("/{qid}", response_model=QuestionAccessRead)
async def check_access(
    current_user: CurrentUser,
    question_access: QuestionAccessDependency,
    qid: UUID | str,
) -> ResourceAccess | QuestionAccessRead:
    try:
        access = await question_access.retrieve_access(current_user, qid)
        if not access:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Access not allowed"
            )
        return access
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail={str(e)}
        ) from e


@router.post(
    "/{question_id}/shares",
    response_model=QuestionAccessRead,
    status_code=status.HTTP_201_CREATED,
)
async def share_question(
    question_id: ID,
    current_user: CurrentUser,
    question_sharing: QuestionSharingDependency,
    payload: ShareQuestionAccessPayload,
) -> ResourceAccess:
    """Updating is the safer version for this"""
    try:
        return await question_sharing.update_user_access(
            current_user,
            payload.target_user_id,
            question_id,
            payload.level,
        )
    except AccessPolicyError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to share question",
        ) from e


@router.post(
    "/shares/batch",
    response_model=ShareQuestionBatchResult,
    status_code=status.HTTP_201_CREATED,
)
async def share_questions_with_users(
    current_user: CurrentUser,
    question_sharing: QuestionSharingDependency,
    payload: ShareQuestionsWithUsersPayload,
) -> dict[str, list[ResourceAccess] | list[ShareQuestionFailure]]:
    try:
        shared, failed = await question_sharing.share_questions_with_users(
            current_user,
            payload.question_ids,
            payload.target_user_ids,
            payload.level,
        )
        return {"shared": shared, "failed": failed}
    except AccessPolicyError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to share question",
        ) from e


@router.patch(
    "/{question_id}/shares/{target_user_id}",
    response_model=QuestionAccessRead,
)
async def update_question_share(
    question_id: ID,
    target_user_id: ID,
    current_user: CurrentUser,
    question_sharing: QuestionSharingDependency,
    payload: UpdateQuestionAccessPayload,
) -> ResourceAccess:
    try:
        return await question_sharing.update_user_access(
            current_user,
            target_user_id,
            question_id,
            payload.level,
        )
    except AccessPolicyError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update question share",
        ) from e


@router.delete(
    "/{question_id}/shares/{target_user_id}",
    response_model=ResourceAccessRevokeResult,
)
async def unshare_question(
    question_id: ID,
    target_user_id: ID,
    current_user: CurrentUser,
    question_sharing: QuestionSharingDependency,
) -> ResourceAccessRevokeResult:
    try:
        return await question_sharing.unshare_with_user(
            current_user,
            target_user_id,
            question_id,
        )
    except AccessPolicyError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to unshare question",
        ) from e
