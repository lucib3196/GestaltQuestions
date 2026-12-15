from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

import pytest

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


class MakeResourceAuthorizer(Protocol):
    """Build a test authorizer for the supplied action policy."""

    def __call__[ActionT](
        self, level: AccessLevel | None, policy: ResourceAccessPolicy[ActionT]
    ) -> ResourceAuthorizer[DeveloperProfile, ActionT]:
        """Bind the fixed resolver and the supplied policy."""
        ...


@pytest.fixture
def make_resource_authorizer() -> MakeResourceAuthorizer:
    def make[ActionT](
        level: AccessLevel | None, policy: ResourceAccessPolicy[ActionT]
    ) -> ResourceAuthorizer[DeveloperProfile, ActionT]:
        return ResourceAuthorizer(FixedAccess(level), policy)

    return make
