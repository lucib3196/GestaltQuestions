from typing import Protocol
from uuid import UUID

from backend.authorization import AccessLevel
from backend.authorization.resources.exceptions import ResourceAccessDenied
from backend.resources.types import Actor

ACCESS_RANK: dict[AccessLevel, int] = {
    AccessLevel.VIEW: 1,
    AccessLevel.EDIT: 2,
    AccessLevel.FULL: 3,
    AccessLevel.OWNER: 4,
}


class EffectiveAccess[ActorT: Actor](Protocol):
    def effective_level(
        self, actor: ActorT, resource_id: UUID
    ) -> AccessLevel | None: ...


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
