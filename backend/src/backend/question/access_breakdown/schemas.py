from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from backend.resources import AccessLevel

from .models import AccessChangeOutcome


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


class QuestionSharePreviewRead(BaseModel):
    """Describe the consequences of a proposed direct permission change."""

    direct: AccessLevel = Field(
        description="The developer's current direct permission on the question."
    )

    proposed_direct: AccessLevel | None = Field(
        description=(
            "The proposed direct permission. A null value represents "
            "removing the existing direct grant."
        )
    )

    before: AccessLevel = Field(
        description=(
            "The developer's current effective permission, accounting for "
            "both direct and inherited collection permissions."
        )
    )

    after: AccessLevel | None = Field(
        description=(
            "The developer's effective permission after the proposed change. "
            "A null value indicates that no individual permission remains."
        )
    )

    before_source: Literal["direct", "collection"] = Field(
        description="The source of the developer's current effective permission."
    )

    after_source: Literal["direct", "collection"] | None = Field(
        description=(
            "The source of the effective permission after the proposed change. "
            "A null value indicates that no individual permission remains."
        )
    )

    effective_changed: bool = Field(
        description=(
            "Whether the proposed change modifies the developer's effective "
            "permission level. A change in source alone does not count."
        )
    )

    published: bool = Field(
        description=(
            "Whether the question is publicly available independently "
            "of individual permissions."
        )
    )

    outcome: AccessChangeOutcome = Field(
        description=(
            "The overall effect of the proposed change. Access may increase, "
            "decrease, remain unchanged, become limited to public access, "
            "or be lost entirely."
        )
    )

    source_restricted: bool = Field(
        description=(
            "Whether the resulting effective permission comes from a "
            "collection whose details the question owner cannot inspect, "
            "with no visible collection providing the same permission level."
        )
    )

    remaining: list[CollectionPathRead] = Field(
        description=(
            "The collection permissions that remain after the proposed change, "
            "limited to collections the question owner is permitted to inspect."
        )
    )
