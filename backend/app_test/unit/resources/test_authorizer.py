from uuid import uuid4

import pytest

from app_test.support.developer import DeveloperActor
from app_test.unit.resources.conftest import MakeResourceAuthorizer
from backend.collections.manager.authorization import CollectionAction, CollectionPolicy
from backend.question.manager.authorizer import QuestionAction, QuestionPolicy
from backend.resources.authorizer.authorizer import ResourceAccessPolicy
from backend.resources.exceptions import ResourceAccessDenied
from backend.resources.models import AccessLevel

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
    make_resource_authorizer: MakeResourceAuthorizer,
    dev_owner: DeveloperActor,
    actual: AccessLevel | None,
    minimum: AccessLevel,
    allowed: bool,
) -> None:
    authorizer = make_resource_authorizer(actual, LEVEL_POLICY)

    assert authorizer.allows_action(dev_owner.profile, uuid4(), minimum) is allowed


def test_require_action_uses_the_supplied_policy(
    make_resource_authorizer: MakeResourceAuthorizer, dev_owner: DeveloperActor
) -> None:
    question_authorizer = make_resource_authorizer(AccessLevel.EDIT, QuestionPolicy)
    collection_authorizer = make_resource_authorizer(AccessLevel.EDIT, CollectionPolicy)
    resource_id = uuid4()

    question_authorizer.require_action(
        dev_owner.profile, resource_id, QuestionAction.UPDATE
    )

    with pytest.raises(ResourceAccessDenied, match="Requires full access"):
        collection_authorizer.require_action(
            dev_owner.profile, resource_id, CollectionAction.UPDATE
        )
