from dataclasses import dataclass
from uuid import UUID

from backend.developer.model import DeveloperProfile
from backend.resources.authorizer.authorizer import (
    ResourceAccessPolicy,
    ResourceAuthorizer,
)
from backend.resources.models import AccessLevel


@dataclass(frozen=True)
class FixedAccess:
    """Return a fixed access level for an authorization test."""

    level: AccessLevel | None

    def resolve_access_level(
        self, _actor: DeveloperProfile, _resource_id: UUID
    ) -> AccessLevel | None:
        """Return the configured level."""
        return self.level


def make_resource_authorizer[ActionT](
    level: AccessLevel | None,
    policy: ResourceAccessPolicy[ActionT],
) -> ResourceAuthorizer[DeveloperProfile, ActionT]:
    """Bind a fixed access resolver to the supplied policy."""
    return ResourceAuthorizer(FixedAccess(level), policy)
