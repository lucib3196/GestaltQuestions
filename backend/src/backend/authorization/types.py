from dataclasses import dataclass
from typing import Protocol, TypeVar, runtime_checkable
from uuid import UUID

from pydantic import BaseModel

from backend.resources.models import AccessLevel


@dataclass
class AccessDecision:
    allowed: bool
    reason: str


# Access Model Protocol must follw the shape
class AccessModelProtocol(Protocol):
    id: UUID | None
    access_level: AccessLevel


AccessModelT = TypeVar("AccessModelT", bound=AccessModelProtocol)


@dataclass
class ResourceAccessResult[AccessModelT: AccessModelProtocol]:
    allowed: bool
    access: AccessModelT | None
    reason: str


@dataclass
class ResourceAccessRevokeResult:
    revoked: bool
    access_id: UUID | None
    access_level: AccessLevel
    owner_profile_id: UUID
    target_profile_id: UUID
    resource_id: UUID | None
    resource_name: str
    reason: str


# Profile must have a minimum of an ID and user_id
@runtime_checkable
class Profile(Protocol):
    id: UUID
    user_id: UUID


ProfileT = TypeVar("ProfileT", bound=Profile)


@runtime_checkable
class ResourceProtocol(Protocol):
    id: UUID | None


ResourceT = TypeVar("ResourceT", bound=ResourceProtocol)


AccessDetailRead = TypeVar("AccessDetailRead", bound=BaseModel)
