from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field

from backend.api.dependencies.core import SessionDep
from backend.api.dependencies.users import CurrentUser
from backend.authorization.profiles.exceptions import ProfileAccessDenied, ProfileNotSet
from backend.developer.model import DeveloperProfile
from backend.resources.access.access import AccessManager
from backend.resources.access.resolver import DirectResourceAccessResolver
from backend.resources.exceptions import (
    ResourceAccessDenied,
    ResourceAccessValidationError,
)
from backend.resources.models import AccessLevel, ResourceAccess, ResourceType
from backend.resources.repository.repositories import (
    ResourceAccessRepository,
    ResourceRepository,
)

from .dependencies.profiles import DeveloperProfileDependency

router = APIRouter(prefix="/resource-access", tags=["Resource Access"])


class ShareLevelPayload(BaseModel):
    """Request a direct access level for a resource."""

    level: AccessLevel


class BatchTargets(BaseModel):
    """Identify the accounts affected by a batch operation."""

    target_user_ids: list[UUID] = Field(min_length=1)


class BatchUpdate(BatchTargets):
    """Set one access level for multiple accounts."""

    level: AccessLevel


class BatchShare(BatchUpdate):
    """Share multiple resources with multiple accounts."""

    resource_ids: list[UUID] = Field(min_length=1)


class GrantRead(BaseModel):
    """Return a direct grant for a question or collection."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resource_id: UUID
    granted_by_id: UUID | None
    granted_to_id: UUID
    access_level: AccessLevel
    created_at: datetime
    updated_at: datetime


class ListedGrantRead(GrantRead):
    """Include the resource type when listing shares."""

    resource_type: ResourceType


class CurrentAccessRead(BaseModel):
    """Describe the caller's access to a resource."""

    resource_id: UUID
    resource_type: ResourceType
    access_level: AccessLevel
    source: Literal["owner", "direct"]


def get_access_manager(session: SessionDep) -> AccessManager[DeveloperProfile]:
    """Build the grant manager for the current request."""
    return AccessManager(session, ResourceAccessRepository(session))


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


AccessDep = Annotated[AccessManager[DeveloperProfile], Depends(get_access_manager)]
ActorDep = Annotated[DeveloperProfile, Depends(get_actor)]
RecipientDep = Annotated[DeveloperProfile, Depends(get_recipient)]


@router.get("/shared-with-me")
def shared_with_me(
    actor: ActorDep, access: AccessDep, resource_type: ResourceType | None = None
) -> list[ListedGrantRead]:
    """List grants received by the current developer."""
    return [
        ListedGrantRead(**grant.model_dump(), resource_type=kind)
        for grant, kind in access.list_shared_with_me(
            actor, resource_type=resource_type
        )
    ]


@router.get("/shared-by-me")
def shared_by_me(
    actor: ActorDep, access: AccessDep, resource_type: ResourceType | None = None
) -> list[ListedGrantRead]:
    """List grants issued by the current developer."""
    return [
        ListedGrantRead(**grant.model_dump(), resource_type=kind)
        for grant, kind in access.list_shared_by_me(actor, resource_type=resource_type)
    ]


@router.get("/{resource_id}")
def get_current_access(
    resource_id: UUID, actor: ActorDep, access: AccessDep, session: SessionDep
) -> CurrentAccessRead:
    """Return access derived from the resource owner or a direct grant."""
    resources = ResourceRepository(session)
    resource = resources.get(resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="Resource does not exist")

    resolver = DirectResourceAccessResolver(
        resources, access, resource_type=resource.type
    )
    level = resolver.resolve_access_level(actor, resource_id)
    if level is None:
        raise HTTPException(status_code=403, detail="Access not allowed")

    return CurrentAccessRead(
        resource_id=resource_id,
        resource_type=resource.type,
        access_level=level,
        source="owner" if level == AccessLevel.OWNER else "direct",
    )


@router.post("/shares/batch", response_model=list[GrantRead])
async def share_batch(
    payload: BatchShare,
    actor: ActorDep,
    access: AccessDep,
    profiles: DeveloperProfileDependency,
) -> list[ResourceAccess]:
    """Create or update grants for each resource and recipient pair."""
    recipients = await get_batch_recipients(payload, profiles)
    return await write_grants(
        access.batch_share_resources,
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
    access: AccessDep,
    profiles: DeveloperProfileDependency,
) -> list[ResourceAccess]:
    """Update existing grants on a resource in one transaction."""
    recipients = await get_batch_recipients(payload, profiles)
    return await write_grants(
        access.batch_update_to, actor, recipients, resource_id, payload.level
    )


@router.post("/{resource_id}/shares/batch/revoke", status_code=204)
async def revoke_batch(
    resource_id: UUID,
    payload: BatchTargets,
    actor: ActorDep,
    access: AccessDep,
    profiles: DeveloperProfileDependency,
) -> Response:
    """Remove matching grants on a resource in one transaction."""
    recipients = await get_batch_recipients(payload, profiles)
    await write_grants(access.batch_remove, actor, recipients, resource_id)
    return Response(status_code=204)


@router.post(
    "/{resource_id}/shares/{target_user_id}", response_model=GrantRead, status_code=201
)
async def create_share(
    resource_id: UUID,
    payload: ShareLevelPayload,
    actor: ActorDep,
    recipient: RecipientDep,
    access: AccessDep,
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
    access: AccessDep,
) -> ResourceAccess:
    """Set the level of an existing direct grant."""
    return await write_grants(
        access.update, actor, recipient, resource_id, payload.level
    )


@router.delete("/{resource_id}/shares/{target_user_id}", status_code=204)
async def revoke_share(
    resource_id: UUID, actor: ActorDep, recipient: RecipientDep, access: AccessDep
) -> Response:
    """Revoke an existing direct grant."""
    await write_grants(access.revoke, actor, recipient, resource_id)
    return Response(status_code=204)
