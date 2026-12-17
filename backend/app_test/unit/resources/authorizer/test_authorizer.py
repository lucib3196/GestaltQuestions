from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app_test.support.authorizers import make_resource_authorizer
from backend.collections.manager.authorization import CollectionAction, CollectionPolicy
from backend.question.manager.authorizer import QuestionAction, QuestionPolicy
from backend.resources import (
    AccessLevel,
    AccessLevelProvider,
    CustomResourceAction,
    ResourceAccessPolicy,
    ResourceAction,
    ResourceAuthorizer,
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
    question_authorizer = make_resource_authorizer(AccessLevel.EDIT, QuestionPolicy)
    collection_authorizer = make_resource_authorizer(AccessLevel.EDIT, CollectionPolicy)
    resource_id = uuid4()

    question_authorizer.require(actor, resource_id, ResourceAction.UPDATE)

    with pytest.raises(ResourceAccessDenied, match="Requires full access"):
        collection_authorizer.require(actor, resource_id, ResourceAction.UPDATE)


def test_standard_and_custom_actions_use_the_correct_policy() -> None:
    """Keep shared operations separate from each subtype's permissions."""
    assert QuestionPolicy.action_type is QuestionAction
    assert CollectionPolicy.action_type is CollectionAction
    assert QuestionPolicy.required_level(ResourceAction.DELETE) is AccessLevel.FULL
    assert CollectionPolicy.required_level(ResourceAction.DELETE) is AccessLevel.OWNER
    assert QuestionPolicy.required_level(QuestionAction.DOWNLOAD) is AccessLevel.VIEW
    assert CollectionPolicy.required_level(CollectionAction.SHARE) is AccessLevel.OWNER
    assert set(QuestionPolicy.actions) == set(QuestionAction)
    assert set(CollectionPolicy.actions) == set(CollectionAction)


def test_missing_actor_is_denied_before_grant_resolution() -> None:
    """Deny actions without passing a missing actor to the resolver."""
    resolver = Mock(spec=AccessLevelProvider)
    authorizer = ResourceAuthorizer(resolver, QuestionPolicy)
    resource_id = uuid4()

    assert not authorizer.allows(None, resource_id, QuestionAction.DOWNLOAD)
    with pytest.raises(ResourceAccessDenied):
        authorizer.require(None, resource_id, QuestionAction.READ_FILE)
    resolver.level_for.assert_not_called()


def test_view_requires_a_grant_even_when_public_details_are_available() -> None:
    """A published detail read does not confer general management access."""
    authorizer = make_resource_authorizer(None, QuestionPolicy)
    actor = SimpleNamespace(id=uuid4())

    for reader in (None, actor):
        assert not authorizer.allows(reader, uuid4(), ResourceAction.VIEW)
