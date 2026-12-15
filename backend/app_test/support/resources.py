from collections.abc import Callable

import pytest
from sqlmodel import Session

from backend.developer.model import DeveloperProfile
from backend.resources.models import Resource, ResourceType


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
