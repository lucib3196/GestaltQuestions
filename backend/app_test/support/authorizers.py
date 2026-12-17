from dataclasses import dataclass
from typing import override
from uuid import UUID

from backend.developer.model import DeveloperProfile
from backend.resources import (
    AccessLevel,
    AccessLevelProvider,
    CustomResourceAction,
    ResourceAccessPolicy,
    ResourceAuthorizer,
)


@dataclass(frozen=True)
class FixedAccess(AccessLevelProvider[DeveloperProfile]):
    """Return a fixed access level for an authorization test."""

    level: AccessLevel | None

    @override
    def level_for(
        self, actor: DeveloperProfile, resource_id: UUID
    ) -> AccessLevel | None:
        """Return the configured level."""
        return self.level


def make_resource_authorizer[ActionT: CustomResourceAction](
    level: AccessLevel | None,
    policy: ResourceAccessPolicy[ActionT],
) -> ResourceAuthorizer[DeveloperProfile, ActionT]:
    """Bind a fixed access provider to the supplied policy."""
    return ResourceAuthorizer(FixedAccess(level), policy)
