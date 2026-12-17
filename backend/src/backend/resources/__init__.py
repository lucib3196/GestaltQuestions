"""Public API for shared resource management."""

from backend.resources.access.authorizer import ResourceAuthorizer
from backend.resources.access.grants import ResourceGrantManager
from backend.resources.access.policy import ResourceAccessPolicy, ResourceAction
from backend.resources.manager import ResourceManager
from backend.resources.models import (
    AccessLevel,
    Resource,
    ResourceAccess,
    ResourceStatus,
    ResourceType,
)
from backend.resources.providers import AccessLevelProvider, DirectAccessProvider

__all__ = [
    "AccessLevel",
    "AccessLevelProvider",
    "DirectAccessProvider",
    "Resource",
    "ResourceAccess",
    "ResourceAccessPolicy",
    "ResourceAction",
    "ResourceAuthorizer",
    "ResourceGrantManager",
    "ResourceManager",
    "ResourceStatus",
    "ResourceType",
]
