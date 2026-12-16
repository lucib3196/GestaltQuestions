from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app_test.support.authorizers import make_resource_authorizer
from backend.collections.manager.authorization import CollectionAction, CollectionPolicy
from backend.question.manager.authorizer import QuestionAction, QuestionPolicy
from backend.resources import (
    AccessLevel,
    Resource,
    ResourceAccessPolicy,
    ResourceAuthorizer,
    ResourceStatus,
    ResourceType,
)
from backend.resources.exceptions import ResourceAccessDenied

LEVEL_POLICY = ResourceAccessPolicy[AccessLevel](
    view_action=AccessLevel.VIEW,
    edit_action=AccessLevel.EDIT,
    delete_action=AccessLevel.FULL,
    required_levels={level: level for level in AccessLevel},
)


@pytest.mark.parametrize(
    ("actual", "minimum", "allowed"),
    [
        (None, AccessLevel.VIEW, False),
        (AccessLevel.VIEW, AccessLevel.VIEW, True),
        (AccessLevel.VIEW, AccessLevel.EDIT, False),
        (AccessLevel.EDIT, AccessLevel.VIEW, True),
        (AccessLevel.FULL, AccessLevel.OWNER, False),
        (AccessLevel.OWNER, AccessLevel.FULL, True),
    ],
)
def test_allows_compares_effective_and_required_levels(
    actual: AccessLevel | None,
    minimum: AccessLevel,
    allowed: bool,
) -> None:
    actor = SimpleNamespace(id=uuid4())
    authorizer = make_resource_authorizer(actual, LEVEL_POLICY)

    assert authorizer.allows_action(actor, uuid4(), minimum) is allowed


def test_require_action_uses_the_supplied_policy() -> None:
    actor = SimpleNamespace(id=uuid4())
    question_authorizer = make_resource_authorizer(AccessLevel.EDIT, QuestionPolicy)
    collection_authorizer = make_resource_authorizer(AccessLevel.EDIT, CollectionPolicy)
    resource_id = uuid4()

    question_authorizer.require_action(actor, resource_id, QuestionAction.UPDATE)

    with pytest.raises(ResourceAccessDenied, match="Requires full access"):
        collection_authorizer.require_action(
            actor, resource_id, CollectionAction.UPDATE
        )


def test_missing_actor_is_denied_before_grant_resolution() -> None:
    """Deny actions without passing a missing actor to the resolver."""
    resolver = Mock()
    authorizer = ResourceAuthorizer(resolver, QuestionPolicy)
    resource_id = uuid4()

    assert not authorizer.allows_action(None, resource_id, QuestionAction.DOWNLOAD)
    with pytest.raises(ResourceAccessDenied):
        authorizer.require_action(None, resource_id, QuestionAction.READ_FILE)
    resolver.resolve_access_level.assert_not_called()


def test_published_details_do_not_grant_general_view_access() -> None:
    """Allow published details without granting the developer VIEW action."""
    authorizer = make_resource_authorizer(None, QuestionPolicy)
    resource = Resource(type=ResourceType.QUESTION, status=ResourceStatus.PUBLISHED)
    actor = SimpleNamespace(id=uuid4())

    authorizer.require_view(None, resource)
    authorizer.require_view(actor, resource)
    assert not authorizer.allows_action(actor, resource.id, QuestionAction.VIEW)
