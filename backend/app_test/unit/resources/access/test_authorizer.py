from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app_test.support.authorizers import make_resource_authorizer
from backend.resources import (
    AccessLevel,
    AccessLevelProvider,
    CustomResourceAction,
    ResourceAccessPolicy,
    ResourceAction,
    ResourceAuthorizer,
)
from backend.resources.exceptions import ResourceAccessDenied
from backend.resources.providers.base import AccessLevelProvider


class ThresholdAction(CustomResourceAction):
    """Exercise each possible permission threshold."""

    INSPECT = "inspect"
    REVISE = "revise"
    EXPORT = "export"
    TRANSFER = "transfer"


LEVEL_POLICY = ResourceAccessPolicy[ThresholdAction](
    action_type=ThresholdAction,
    actions={
        ThresholdAction.INSPECT: AccessLevel.VIEW,
        ThresholdAction.REVISE: AccessLevel.EDIT,
        ThresholdAction.EXPORT: AccessLevel.FULL,
        ThresholdAction.TRANSFER: AccessLevel.OWNER,
    },
)
FULL_POLICY = ResourceAccessPolicy[ThresholdAction](
    action_type=ThresholdAction,
    view=AccessLevel.OWNER,
    update=AccessLevel.OWNER,
    delete=AccessLevel.OWNER,
    actions={
        ThresholdAction.INSPECT: AccessLevel.OWNER,
        ThresholdAction.REVISE: AccessLevel.OWNER,
        ThresholdAction.EXPORT: AccessLevel.OWNER,
        ThresholdAction.TRANSFER: AccessLevel.OWNER,
    },
)


@pytest.mark.parametrize(
    ("actual", "minimum", "allowed"),
    [
        (None, ThresholdAction.INSPECT, False),
        (AccessLevel.VIEW, ThresholdAction.INSPECT, True),
        (AccessLevel.VIEW, ThresholdAction.REVISE, False),
        (AccessLevel.EDIT, ThresholdAction.INSPECT, True),
        (AccessLevel.FULL, ThresholdAction.TRANSFER, False),
        (AccessLevel.OWNER, ThresholdAction.EXPORT, True),
    ],
)
def test_allows_compares_effective_and_required_levels(
    actual: AccessLevel | None,
    minimum: ThresholdAction,
    allowed: bool,
) -> None:
    actor = SimpleNamespace(id=uuid4())
    authorizer = make_resource_authorizer(actual, LEVEL_POLICY)

    assert authorizer.allows(actor, uuid4(), minimum) is allowed


def test_require_action_uses_the_supplied_policy() -> None:
    actor = SimpleNamespace(id=uuid4())
    authorizer = make_resource_authorizer(AccessLevel.OWNER, FULL_POLICY)
    other_authorizer = make_resource_authorizer(AccessLevel.EDIT, LEVEL_POLICY)

    resource_id = uuid4()

    authorizer.require(actor, resource_id, ResourceAction.DELETE)

    with pytest.raises(ResourceAccessDenied, match="Requires full access"):
        other_authorizer.require(actor, resource_id, ResourceAction.DELETE)


def test_missing_actor_is_denied_before_grant_resolution() -> None:
    resolver = Mock(spec=AccessLevelProvider)
    resource_id = uuid4()
    authorizer = ResourceAuthorizer(resolver, LEVEL_POLICY)
    assert not authorizer.allows(None, resource_id, ThresholdAction.EXPORT)
    with pytest.raises(ResourceAccessDenied):
        authorizer.require(None, resource_id, ThresholdAction.EXPORT)
    resolver.level_for.assert_not_called()
