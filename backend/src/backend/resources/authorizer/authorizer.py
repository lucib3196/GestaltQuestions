from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, Protocol
from uuid import UUID

from backend.resources.exceptions import ResourceAccessDenied
from backend.resources.models import AccessLevel
from backend.resources.types import Actor

ACCESS_RANK: dict[AccessLevel, int] = {
    AccessLevel.VIEW: 1,
    AccessLevel.EDIT: 2,
    AccessLevel.FULL: 3,
    AccessLevel.OWNER: 4,
}


# Policy defines actions and maps to appropriate level
@dataclass(frozen=True)
class ResourceAccessPolicy[ActionT]:
    view_action: ActionT
    edit_action: ActionT
    delete_action: ActionT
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

    def require_operation(
        self,
        actor: ActorT,
        resource_id: UUID,
        operation: Literal["view", "edit", "delete"],
    ) -> None:
        """Require access for a standard resource operation."""
        actions = {
            "view": self._policy.view_action,
            "edit": self._policy.edit_action,
            "delete": self._policy.delete_action,
        }
        self.require_action(actor, resource_id, actions[operation])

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
