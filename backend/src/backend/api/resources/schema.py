from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from backend.resources import AccessLevel, ResourceType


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


class GrantRecipientRead(GrantRead):
    """Include the recipient's account details for the resource owner."""

    user_id: UUID
    first_name: str
    last_name: str
    email: str
    username: str | None


class ListedGrantRead(GrantRead):
    """Include the resource type when listing shares."""

    resource_type: ResourceType


class CurrentAccessRead(BaseModel):
    """Describe the caller's access to a resource."""

    resource_id: UUID
    resource_type: ResourceType
    access_level: AccessLevel
    source: Literal["owner", "direct", "collection"]


class CollectionPathRead(BaseModel):
    """Show a delegated role only for a collection the caller may inspect."""

    id: UUID
    title: str
    level: AccessLevel


class QuestionCollaboratorRead(BaseModel):
    """Describe one visible collaborator and their effective role."""

    user_id: UUID
    name: str
    direct: AccessLevel | None
    effective: AccessLevel
    source: Literal["direct", "collection"]
    source_restricted: bool
    paths: list[CollectionPathRead]


class QuestionAccessRead(BaseModel):
    """Return the owner separately from visible collaborators."""

    owner_user_id: UUID
    published: bool
    direct_count: int
    people: list[QuestionCollaboratorRead]


class MyQuestionAccessRead(BaseModel):
    """Explain the signed-in developer's question access."""

    direct: AccessLevel | None
    effective: AccessLevel
    source: Literal["owner", "direct", "collection"]
    published: bool
    paths: list[CollectionPathRead]


class QuestionSharePreviewRequest(BaseModel):
    """Preview an existing grant change, using explicit null for removal."""

    model_config = ConfigDict(extra="forbid")

    target_user_id: UUID
    proposed_direct: (
        Literal[AccessLevel.VIEW, AccessLevel.EDIT, AccessLevel.FULL] | None
    )


class QuestionSharePreviewRead(BaseModel):
    """Explain the result of a proposed change without exposing private paths."""

    direct: AccessLevel
    proposed_direct: AccessLevel | None
    before: AccessLevel
    after: AccessLevel | None
    before_source: Literal["direct", "collection"]
    after_source: Literal["direct", "collection"] | None
    effective_changed: bool
    published: bool
    outcome: Literal["unchanged", "reduced", "increased", "public_only", "none"]
    source_restricted: bool
    remaining: list[CollectionPathRead]
