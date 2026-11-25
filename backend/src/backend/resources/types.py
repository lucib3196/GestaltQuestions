from typing import Protocol
from uuid import UUID

from backend.resources.models import AccessLevel


class Actor(Protocol):
    @property
    def id(self) -> UUID: ...


class ResourceSubtype(Protocol):
    @property
    def id(self) -> UUID: ...


class ActionPolicy[ActionT](Protocol):
    def required_level(self, action: ActionT) -> AccessLevel: ...


class ResourceManagerPolicy[ActionT](ActionPolicy[ActionT], Protocol):
    @property
    def view_action(self) -> ActionT: ...

    @property
    def edit_action(self) -> ActionT: ...

    @property
    def delete_action(self) -> ActionT: ...


class EffectiveAccess[ActorT: Actor](Protocol):
    def effective_level(
        self, actor: ActorT, resource_id: UUID
    ) -> AccessLevel | None: ...
