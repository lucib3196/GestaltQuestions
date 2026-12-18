from types import SimpleNamespace
from uuid import uuid4

import pytest

from backend.resources import (
    AccessLevel,
    DirectAccessProvider,
    Resource,
    ResourceAccess,
    ResourceType,
)


@pytest.fixture
def direct_access() -> SimpleNamespace:
    actor = SimpleNamespace(id=uuid4())
    resource = Resource(
        type=ResourceType.QUESTION,
        owner_id=uuid4(),
    )
    grant = ResourceAccess(
        resource_id=resource.id,
        granted_to_id=actor.id,
        access_level=AccessLevel.VIEW,
    )

    resources = {resource.id: resource}
    grants = {(actor.id, resource.id): grant}
    provider = DirectAccessProvider(
        SimpleNamespace(get_for_authorization=resources.get),
        SimpleNamespace(
            get_grant=lambda actor_id, resource_id: grants.get((actor_id, resource_id))
        ),
        resource_type=ResourceType.QUESTION,
    )
    return SimpleNamespace(
        actor=actor,
        resource=resource,
        grant=grant,
        provider=provider,
    )


def test_owner_takes_precedence_over_direct_grant(
    direct_access: SimpleNamespace,
) -> None:
    direct_access.resource.owner_id = direct_access.actor.id

    assert (
        direct_access.provider.level_for(direct_access.actor, direct_access.resource.id)
        is AccessLevel.OWNER
    )


@pytest.mark.parametrize(
    "level", [AccessLevel.VIEW, AccessLevel.EDIT, AccessLevel.FULL]
)
def test_returns_direct_grant_level(
    direct_access: SimpleNamespace,
    level: AccessLevel,
) -> None:
    direct_access.grant.access_level = level

    assert (
        direct_access.provider.level_for(direct_access.actor, direct_access.resource.id)
        is level
    )


def test_unrelated_actor_has_no_access(
    direct_access: SimpleNamespace,
) -> None:
    other_actor = SimpleNamespace(id=uuid4())

    assert (
        direct_access.provider.level_for(other_actor, direct_access.resource.id) is None
    )


def test_missing_resource_has_no_access(
    direct_access: SimpleNamespace,
) -> None:
    assert direct_access.provider.level_for(direct_access.actor, uuid4()) is None


@pytest.mark.parametrize("is_owner", [False, True])
def test_wrong_resource_type_has_no_access(
    direct_access: SimpleNamespace,
    is_owner: bool,
) -> None:
    direct_access.resource.type = ResourceType.COLLECTION
    if is_owner:
        direct_access.resource.owner_id = direct_access.actor.id

    assert (
        direct_access.provider.level_for(direct_access.actor, direct_access.resource.id)
        is None
    )
