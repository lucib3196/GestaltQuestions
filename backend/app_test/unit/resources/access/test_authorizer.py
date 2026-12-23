from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app_test.support.authorizers import make_resource_authorizer
from backend.resources import (
    AccessLevel,
    CustomResourceAction,
    DirectAccessProvider,
    ResourceAccessPolicy,
    ResourceAction,
    ResourceAuthorizer,
    ResourceType,
)
from backend.resources.exceptions import ResourceAccessDenied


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
    resource_id = uuid4()
    default_authorizer = make_resource_authorizer(AccessLevel.FULL, LEVEL_POLICY)
    restricted_authorizer = make_resource_authorizer(AccessLevel.FULL, FULL_POLICY)

    default_authorizer.require(actor, resource_id, ResourceAction.DELETE)

    with pytest.raises(ResourceAccessDenied, match="Requires owner access"):
        restricted_authorizer.require(actor, resource_id, ResourceAction.DELETE)


def test_missing_actor_is_denied_before_grant_resolution() -> None:
    resources, grants = Mock(), Mock()
    resolver = DirectAccessProvider(
        resources, grants, resource_type=ResourceType.QUESTION
    )
    resource_id = uuid4()
    authorizer = ResourceAuthorizer(resolver, LEVEL_POLICY)
    assert not authorizer.allows(None, resource_id, ThresholdAction.EXPORT)
    with pytest.raises(ResourceAccessDenied):
        authorizer.require(None, resource_id, ThresholdAction.EXPORT)
    resources.get_for_authorization.assert_not_called()
    grants.get_grant.assert_not_called()
