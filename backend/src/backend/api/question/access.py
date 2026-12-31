"""Expose question access explanations and permission change previews."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from starlette import status

from backend.api.accounts.dependencies import get_current_user_id
from backend.api.developer.dependencies import DeveloperActorDep
from backend.api.resources.dependencies import begin_access_snapshot
from backend.question.access_breakdown.schemas import (
    MyQuestionAccessRead,
    QuestionAccessRead,
    QuestionSharePreviewRead,
)
from backend.resources.exceptions import ResourceAccessDenied, ResourceNotFound

from .dependencies import QuestionAccessBreakdownDep
from .schema import QuestionSharePreviewRequest

router = APIRouter(
    prefix="/{question_id}/access",
    tags=["Question Access"],
    dependencies=[
        Depends(get_current_user_id),
        Depends(begin_access_snapshot),
    ],
)


@router.get("/breakdown")
def question_access_breakdown(
    question_id: UUID,
    actor: DeveloperActorDep,
    service: QuestionAccessBreakdownDep,
    response: Response,
) -> QuestionAccessRead:
    """Explain the effective permissions of visible question collaborators."""
    response.headers["Cache-Control"] = "private, no-store"

    try:
        return service.get_breakdown(actor, question_id)
    except ResourceNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found",
        ) from exc
    except ResourceAccessDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the owner can inspect access",
        ) from exc


@router.get("/me")
def explain_my_question_access(
    question_id: UUID,
    actor: DeveloperActorDep,
    service: QuestionAccessBreakdownDep,
    response: Response,
) -> MyQuestionAccessRead:
    """Explain the authenticated developer's question access."""
    response.headers["Cache-Control"] = "private, no-store"

    try:
        return service.get_my_access(actor, question_id)
    except ResourceNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found",
        ) from exc
    except ResourceAccessDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access not allowed",
        ) from exc


@router.post("/share-preview")
def preview_question_share(
    question_id: UUID,
    payload: QuestionSharePreviewRequest,
    actor: DeveloperActorDep,
    service: QuestionAccessBreakdownDep,
    response: Response,
) -> QuestionSharePreviewRead:
    """Preview a direct permission change without saving it."""
    response.headers["Cache-Control"] = "private, no-store"

    try:
        return service.preview_change(
            actor=actor,
            question_id=question_id,
            target_user_id=payload.target_user_id,
            proposed_direct=payload.proposed_direct,
        )
    except ResourceNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question or direct grant not found",
        ) from exc
    except ResourceAccessDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the owner can preview changes",
        ) from exc
