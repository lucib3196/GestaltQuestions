from collections.abc import Mapping
from typing import Protocol
from uuid import UUID

from pydantic import BaseModel

from backend.resources.exceptions import ResourceAccessDenied
from backend.resources.models import AccessLevel, Resource, ResourceStatus
from backend.resources.types import Actor

ACCESS_RANK: dict[AccessLevel, int] = {
    AccessLevel.VIEW: 1,
    AccessLevel.EDIT: 2,
    AccessLevel.FULL: 3,
    AccessLevel.OWNER: 4,
}


# Policy defines actions and maps to appropriate level


class ResourceAccessPolicy[ActionT](BaseModel):
    view_action: ActionT
    edit_action: ActionT
    delete_action: ActionT
    allow_published_view: bool = False
    required_levels: Mapping[ActionT, AccessLevel]


class AccessLevelResolver[ActorT: Actor](Protocol):
    def resolve_access_level(
        self, actor: ActorT, resource_id: UUID
    ) -> AccessLevel | None:
        """Resolve the actor's access level for a resource."""
        ...


class ResourceAuthorizer[ActorT: Actor, ActionT]:
    def __init__(
        self, access: AccessLevelResolver[ActorT], policy: ResourceAccessPolicy[ActionT]
    ) -> None:
        self._access = access
        self._policy = policy

    def require_view(self, actor: ActorT | None, resource: Resource) -> None:
        """Authorize viewing a resource."""
        if (
            self._policy.allow_published_view
            and resource.status == ResourceStatus.PUBLISHED
        ):
            return
        if actor is None:
            raise ResourceAccessDenied(
                reason=f"{resource.type.value.capitalize()} view access required",
                resource_id=str(resource.id),
            )
        self.require_action(actor, resource.id, self._policy.view_action)

    def require_edit(self, actor: ActorT, resource: Resource) -> None:
        """Authorize editing a resource."""
        self.require_action(actor, resource.id, self._policy.edit_action)

    def require_delete(self, actor: ActorT, resource: Resource) -> None:
        """Authorize deleting a resource."""
        self.require_action(actor, resource.id, self._policy.delete_action)

    def allows_action(self, actor: ActorT, resource_id: UUID, action: ActionT) -> bool:
        required = self._policy.required_levels[action]
        actual = self._access.resolve_access_level(actor, resource_id)
        return actual is not None and ACCESS_RANK[actual] >= ACCESS_RANK[required]

    def require_action(self, actor: ActorT, resource_id: UUID, action: ActionT) -> None:
        """Raise when the actor cannot perform the action."""
        if self.allows_action(actor, resource_id, action):
            return

        required = self._policy.required_levels[action]
        raise ResourceAccessDenied(
            reason=f"Requires {required.value} access",
            resource_id=str(resource_id),
        )
