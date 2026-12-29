from typing import override
from uuid import UUID

from backend.resources.models import AccessLevel, ResourceType
from backend.resources.repository import ResourceAccessRepository, ResourceRepository
from backend.resources.types import Actor

from .base import AccessLevelProvider


class DirectAccessProvider[ActorT: Actor](AccessLevelProvider[ActorT]):
    """Determine access through resource ownership or a direct grant."""

    def __init__(
        self,
        resources: ResourceRepository,
        grants: ResourceAccessRepository,
        *,
        resource_type: ResourceType,
    ) -> None:
        """Configure lookups for the expected resource type."""
        self._resources = resources
        self._grants = grants
        self._resource_type = resource_type

    @override
    def level_for(self, actor: ActorT | None, resource_id: UUID) -> AccessLevel | None:
        """Return the current direct level for a resource of the expected type."""
        if not actor:
            return None
        resource = self._resources.get_for_authorization(resource_id)
        if resource is None or resource.type != self._resource_type:
            return None
        if resource.owner_id == actor.id:
            return AccessLevel.OWNER

        grant = self._grants.get_grant(actor.id, resource_id)
        return grant.access_level if grant is not None else None
