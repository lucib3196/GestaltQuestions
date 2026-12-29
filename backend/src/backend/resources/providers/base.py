from abc import ABC, abstractmethod
from uuid import UUID

from backend.resources.models import AccessLevel
from backend.resources.types import Actor


class AccessLevelProvider[ActorT: Actor](ABC):
    """Provide an actor's access level for a resource."""

    @abstractmethod
    def level_for(
        self,
        actor: ActorT | None,
        resource_id: UUID,
    ) -> AccessLevel | None:
        """Return the applicable access level, or None."""
        raise NotImplementedError
