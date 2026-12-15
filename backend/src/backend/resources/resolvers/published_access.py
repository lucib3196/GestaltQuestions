from uuid import UUID

from backend.resources.access.access import AccessManager
from backend.resources.models import AccessLevel, ResourceType
from backend.resources.repository.repositories import ResourceRepository
from backend.resources.types import Actor


class PublishedResourceAccessResolver[ActorT: Actor]:
    """Resolve ownership and direct grants, then published VIEW access."""

    def __init__(
        self,
        resources: ResourceRepository,
        grants: AccessManager[ActorT],
        *,
        resource_type: ResourceType,
    ) -> None:
        """Configure lookups for the expected resource type."""
        self._resources = resources
        self._grants = grants
        self._resource_type = resource_type

    def resolve_access_level(
        self, actor: ActorT, resource_id: UUID
    ) -> AccessLevel | None:
        """Return the access level from ownership, a grant, or publication."""
        resource = self._resources.get(resource_id)
        if resource is None or resource.type != self._resource_type:
            return None
        if resource.owner_id == actor.id:
            return AccessLevel.OWNER

        grant = self._grants.get(actor, resource_id)
        if grant:
            return grant.access_level

        if resource.status == "published":
            return AccessLevel.VIEW
        return None
