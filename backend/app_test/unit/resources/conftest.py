from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID

import pytest
from sqlmodel import Session

from backend.developer.model import DeveloperProfile
from backend.resources.authorizer.authorizer import ResourceAuthorizer
from backend.resources.models import AccessLevel, Resource, ResourceType


@dataclass(frozen=True)
class FixedAccess:
    level: AccessLevel | None

    def effective_level(
        self, _actor: DeveloperProfile, _resource_id: UUID
    ) -> AccessLevel | None:
        return self.level


@pytest.fixture
def make_resource_authorizer() -> Callable[
    [AccessLevel | None], ResourceAuthorizer[DeveloperProfile]
]:
    def make(level: AccessLevel | None) -> ResourceAuthorizer[DeveloperProfile]:
        return ResourceAuthorizer(FixedAccess(level))

    return make


@pytest.fixture
def make_resource(
    db_session: Session,
) -> Callable[[DeveloperProfile, ResourceType], Resource]:
    def make(owner: DeveloperProfile, kind: ResourceType) -> Resource:
        resource = Resource(owner_id=owner.id, type=kind)
        db_session.add(resource)
        db_session.commit()
        return resource

    return make
