from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.concurrency import run_in_threadpool
from sqlmodel import col, select

from backend.accounts import User
from backend.api.accounts.dependencies import CurrentUser, get_current_user_id
from backend.api.dependencies import SessionDep
from backend.api.developer.dependencies import DeveloperProfileDependency
from backend.api.question.dependencies import ManagementQuestionAccessResolverDep
from backend.authorization.profiles.exceptions import ProfileAccessDenied, ProfileNotSet
from backend.developer.model import DeveloperProfile
from backend.resources import (
    AccessLevel,
    DirectAccessProvider,
    ResourceAccess,
    ResourceType,
)
from backend.resources.exceptions import (
    ResourceAccessDenied,
    ResourceAccessValidationError,
    ResourceNotFound,
)

from .access_breakdown import QuestionAccessBreakdownService
from .dependencies import (
    ResourceAccessRepoDep,
    ResourceGrantsDep,
    ResourceRepoDep,
    begin_access_snapshot,
)
from .schema import (
    BatchShare,
    BatchTargets,
    BatchUpdate,
    CurrentAccessRead,
    GrantRead,
    GrantRecipientRead,
    ListedGrantRead,
    MyQuestionAccessRead,
    QuestionAccessRead,
    QuestionSharePreviewRead,
    QuestionSharePreviewRequest,
    ShareLevelPayload,
)

router = APIRouter(prefix="/resource-access", tags=["Resource Access"])


async def require_profile(
    profiles: DeveloperProfileDependency, user_id: str | UUID
) -> DeveloperProfile:
    """Resolve an account to an existing developer profile."""
    try:
        return await profiles.get_profile(user_id)
    except ProfileAccessDenied as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ProfileNotSet as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


async def get_actor(
    current_user: CurrentUser, profiles: DeveloperProfileDependency
) -> DeveloperProfile:
    """Resolve the authenticated developer."""
    return await require_profile(profiles, current_user)


async def get_recipient(
    target_user_id: UUID, profiles: DeveloperProfileDependency
) -> DeveloperProfile:
    """Resolve the recipient of a direct grant."""
    return await require_profile(profiles, target_user_id)


async def get_batch_recipients(
    payload: BatchTargets, profiles: DeveloperProfileDependency
) -> list[DeveloperProfile]:
    """Resolve each distinct batch recipient once."""
    return [
        await require_profile(profiles, user_id)
        for user_id in dict.fromkeys(payload.target_user_ids)
    ]


async def write_grants[T](operation: Callable[..., T], *args: object) -> T:
    """Run a synchronous grant write and map policy errors to HTTP responses."""
    try:
        return await run_in_threadpool(operation, *args)
    except ResourceAccessDenied as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ResourceAccessValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


ActorDep = Annotated[DeveloperProfile, Depends(get_actor)]
RecipientDep = Annotated[DeveloperProfile, Depends(get_recipient)]


@router.get("/shared-with-me")
def shared_with_me(
    actor: ActorDep,
    access: ResourceGrantsDep,
    resource_type: ResourceType | None = None,
) -> list[ListedGrantRead]:
    """List grants received by the current developer."""
    return [
        ListedGrantRead(**grant.model_dump(), resource_type=kind)
        for grant, kind in access.list_granted_to(actor, resource_type=resource_type)
    ]


@router.get("/shared-by-me")
def shared_by_me(
    actor: ActorDep,
    access: ResourceGrantsDep,
    resource_type: ResourceType | None = None,
) -> list[ListedGrantRead]:
    """List grants issued by the current developer."""
    return [
        ListedGrantRead(**grant.model_dump(), resource_type=kind)
        for grant, kind in access.list_granted_by(actor, resource_type=resource_type)
    ]


@router.get("/{resource_id}")
def get_current_access(
    resource_id: UUID,
    actor: ActorDep,
    grants: ResourceAccessRepoDep,
    resources: ResourceRepoDep,
    question_access: ManagementQuestionAccessResolverDep,
) -> CurrentAccessRead:
    """Return the caller's effective resource permission."""
    resource = resources.get_for_authorization(resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource does not exist")

    if resource.type == ResourceType.QUESTION:
        access = question_access.resolve(actor, resource_id)
        if access is None:
            raise HTTPException(status_code=403, detail="Access not allowed")

        return CurrentAccessRead(
            resource_id=resource_id,
            resource_type=resource.type,
            access_level=access.level,
            source=access.source,
        )

    provider = DirectAccessProvider[DeveloperProfile](
        resources, grants, resource_type=resource.type
    )
    level = provider.level_for(actor, resource_id)
    if level is None:
        raise HTTPException(status_code=403, detail="Access not allowed")

    return CurrentAccessRead(
        resource_id=resource_id,
        resource_type=resource.type,
        access_level=level,
        source="owner" if level == AccessLevel.OWNER else "direct",
    )


@router.get(
    "/{resource_id}/breakdown",
    dependencies=[Depends(get_current_user_id), Depends(begin_access_snapshot)],
)
def question_access_breakdown(
    resource_id: UUID,
    actor: ActorDep,
    session: SessionDep,
    response: Response,
) -> QuestionAccessRead:
    """Explain question access to the current owner."""
    response.headers["Cache-Control"] = "private, no-store"
    try:
        return QuestionAccessBreakdownService(session).get_breakdown(actor, resource_id)
    except ResourceNotFound as exc:
        raise HTTPException(status_code=404, detail="Question not found") from exc
    except ResourceAccessDenied as exc:
        raise HTTPException(
            status_code=403, detail="Only the owner can inspect access"
        ) from exc


@router.get(
    "/{resource_id}/me",
    dependencies=[Depends(get_current_user_id), Depends(begin_access_snapshot)],
)
def explain_my_question_access(
    resource_id: UUID,
    actor: ActorDep,
    session: SessionDep,
    response: Response,
) -> MyQuestionAccessRead:
    """Show the authenticated developer their own question access."""
    response.headers["Cache-Control"] = "private, no-store"
    try:
        return QuestionAccessBreakdownService(session).get_my_access(actor, resource_id)
    except ResourceNotFound as exc:
        raise HTTPException(status_code=404, detail="Question not found") from exc
    except ResourceAccessDenied as exc:
        raise HTTPException(status_code=403, detail="Access not allowed") from exc


@router.post(
    "/{resource_id}/share-preview",
    dependencies=[Depends(get_current_user_id), Depends(begin_access_snapshot)],
)
def preview_question_share(
    resource_id: UUID,
    payload: QuestionSharePreviewRequest,
    actor: ActorDep,
    session: SessionDep,
    response: Response,
) -> QuestionSharePreviewRead:
    """Preview an owner-requested role change without saving it."""
    response.headers["Cache-Control"] = "private, no-store"
    try:
        return QuestionAccessBreakdownService(session).preview_change(
            actor, resource_id, payload
        )
    except ResourceNotFound as exc:
        raise HTTPException(
            status_code=404, detail="Question or direct grant not found"
        ) from exc
    except ResourceAccessDenied as exc:
        raise HTTPException(
            status_code=403, detail="Only the owner can preview changes"
        ) from exc


@router.get("/{resource_id}/shares")
def list_resource_shares(
    resource_id: UUID,
    actor: ActorDep,
    resources: ResourceRepoDep,
    session: SessionDep,
) -> list[GrantRecipientRead]:
    """List direct grants and account details for a resource owned by the caller."""
    resource = resources.get_for_authorization(resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource does not exist")
    if resource.owner_id != actor.id:
        raise HTTPException(status_code=403, detail="Only the owner can list shares")

    statement = (
        select(ResourceAccess, User)
        .join(
            DeveloperProfile,
            col(DeveloperProfile.id) == col(ResourceAccess.granted_to_id),
        )
        .join(User, col(User.id) == col(DeveloperProfile.user_id))
        .where(col(ResourceAccess.resource_id) == resource_id)
        .order_by(col(ResourceAccess.created_at).desc(), col(ResourceAccess.id))
    )
    return [
        GrantRecipientRead(
            **grant.model_dump(),
            user_id=user.id,
            first_name=user.first_name,
            last_name=user.last_name,
            email=user.email,
            username=user.username,
        )
        for grant, user in session.exec(statement)
    ]


@router.post("/shares/batch", response_model=list[GrantRead])
async def share_batch(
    payload: BatchShare,
    actor: ActorDep,
    access: ResourceGrantsDep,
    profiles: DeveloperProfileDependency,
) -> list[ResourceAccess]:
    """Create direct grants without modifying existing permissions."""
    recipients = await get_batch_recipients(payload, profiles)
    return await write_grants(
        access.grant_for_resources,
        actor,
        recipients,
        payload.resource_ids,
        payload.level,
    )


@router.patch("/{resource_id}/shares/batch", response_model=list[GrantRead])
async def update_batch(
    resource_id: UUID,
    payload: BatchUpdate,
    actor: ActorDep,
    access: ResourceGrantsDep,
    profiles: DeveloperProfileDependency,
) -> list[ResourceAccess]:
    """Update existing grants on a resource in one transaction."""
    recipients = await get_batch_recipients(payload, profiles)
    return await write_grants(
        access.update_many, actor, recipients, resource_id, payload.level
    )


@router.post("/{resource_id}/shares/batch/revoke", status_code=204)
async def revoke_batch(
    resource_id: UUID,
    payload: BatchTargets,
    actor: ActorDep,
    access: ResourceGrantsDep,
    profiles: DeveloperProfileDependency,
) -> Response:
    """Remove matching grants on a resource in one transaction."""
    recipients = await get_batch_recipients(payload, profiles)
    await write_grants(access.revoke_many, actor, recipients, resource_id)
    return Response(status_code=204)


@router.post(
    "/{resource_id}/shares/{target_user_id}", response_model=GrantRead, status_code=201
)
async def create_share(
    resource_id: UUID,
    payload: ShareLevelPayload,
    actor: ActorDep,
    recipient: RecipientDep,
    access: ResourceGrantsDep,
) -> ResourceAccess:
    """Create a direct grant for a recipient."""
    return await write_grants(
        access.grant, actor, recipient, resource_id, payload.level
    )


@router.patch("/{resource_id}/shares/{target_user_id}", response_model=GrantRead)
async def update_share(
    resource_id: UUID,
    payload: ShareLevelPayload,
    actor: ActorDep,
    recipient: RecipientDep,
    access: ResourceGrantsDep,
) -> ResourceAccess:
    """Set the level of an existing direct grant."""
    return await write_grants(
        access.update, actor, recipient, resource_id, payload.level
    )


@router.delete("/{resource_id}/shares/{target_user_id}", status_code=204)
async def revoke_share(
    resource_id: UUID,
    actor: ActorDep,
    recipient: RecipientDep,
    access: ResourceGrantsDep,
) -> Response:
    """Revoke an existing direct grant."""
    await write_grants(access.revoke, actor, recipient, resource_id)
    return Response(status_code=204)
