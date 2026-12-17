from uuid import UUID

from backend.resources.exceptions import ResourceAccessDenied
from backend.resources.models import AccessLevel
from backend.resources.providers.base import AccessLevelProvider
from backend.resources.types import Actor

from .policy import CustomResourceAction, ResourceAccessPolicy, ResourceAction

ACCESS_RANK: dict[AccessLevel, int] = {
    AccessLevel.VIEW: 1,
    AccessLevel.EDIT: 2,
    AccessLevel.FULL: 3,
    AccessLevel.OWNER: 4,
}


class ResourceAuthorizer[ActorT: Actor, ActionT: CustomResourceAction]:
    """Authorize resource actions using an access provider and policy."""

    def __init__(
        self,
        access: AccessLevelProvider[ActorT],
        policy: ResourceAccessPolicy[ActionT],
    ) -> None:
        """Bind the access provider and authorization policy."""
        self._access = access
        self._policy = policy

    def allows(
        self,
        actor: ActorT | None,
        resource_id: UUID,
        action: ResourceAction | ActionT,
    ) -> bool:
        """Determine whether the actor can perform the action."""
        if actor is None:
            return False

        actual = self._access.level_for(actor, resource_id)
        required = self._policy.required_level(action)

        return actual is not None and ACCESS_RANK[actual] >= ACCESS_RANK[required]

    def require(
        self,
        actor: ActorT | None,
        resource_id: UUID,
        action: ResourceAction | ActionT,
    ) -> None:
        """Raise an exception when the actor lacks permission."""
        if self.allows(actor, resource_id, action):
            return

        required = self._policy.required_level(action)

        raise ResourceAccessDenied(
            reason=f"Requires {required.value} access",
            resource_id=str(resource_id),
        )
