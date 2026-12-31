from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from backend.resources import AccessLevel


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
