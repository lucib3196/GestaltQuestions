from uuid import UUID

from backend.resources.exceptions import ResourceAccessDenied
from backend.resources.models import AccessLevel
from backend.resources.types import ActionPolicy, Actor, EffectiveAccess

ACCESS_RANK: dict[AccessLevel, int] = {
    AccessLevel.VIEW: 1,
    AccessLevel.EDIT: 2,
    AccessLevel.FULL: 3,
    AccessLevel.OWNER: 4,
}


class ResourceAuthorizer[ActorT: Actor]:
    def __init__(self, access: EffectiveAccess[ActorT]) -> None:
        self._access = access

    def allows(
        self, actor: ActorT, resource_id: UUID, minimum_level: AccessLevel
    ) -> bool:
        actual = self._access.effective_level(actor, resource_id)
        return actual is not None and ACCESS_RANK[actual] >= ACCESS_RANK[minimum_level]

    def require(
        self, actor: ActorT, resource_id: UUID, minimum_level: AccessLevel
    ) -> None:
        if not self.allows(actor, resource_id, minimum_level):
            raise ResourceAccessDenied(
                reason=f"Requires {minimum_level.value} access",
                resource_id=str(resource_id),
            )

    def require_action[ActionT](
        self,
        actor: ActorT,
        resource_id: UUID,
        action: ActionT,
        *,
        policy: ActionPolicy[ActionT],
    ) -> None:
        """Require the level specified by the action policy."""
        self.require(actor, resource_id, policy.required_level(action))
