"""Public API for shared resource management."""

from backend.resources.access.access import AccessManager
from backend.resources.authorizer.authorizer import (
    ResourceAccessPolicy,
    ResourceAuthorizer,
)
from backend.resources.manager.manager import RecordResourceManager, ResourceManager
from backend.resources.models import (
    AccessLevel,
    Resource,
    ResourceAccess,
    ResourceStatus,
    ResourceType,
)

__all__ = [
    "AccessLevel",
    "AccessManager",
    "RecordResourceManager",
    "Resource",
    "ResourceAccess",
    "ResourceAccessPolicy",
    "ResourceAuthorizer",
    "ResourceManager",
    "ResourceStatus",
    "ResourceType",
]
