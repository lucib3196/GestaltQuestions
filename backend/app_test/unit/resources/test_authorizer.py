from collections.abc import Callable
from uuid import uuid4

import pytest

from app_test.support.developer import DeveloperActor
from backend.developer.collections.actions import (
    DeveloperCollectionAction,
    DeveloperCollectionPolicy,
)
from backend.developer.model import DeveloperProfile
from backend.developer.questions.actions import (
    DeveloperQuestionAction,
    DeveloperQuestionPolicy,
)
from backend.resources.authorizer.authorizer import ResourceAuthorizer
from backend.resources.exceptions import ResourceAccessDenied
from backend.resources.models import AccessLevel

type MakeAuthorizer = Callable[
    [AccessLevel | None], ResourceAuthorizer[DeveloperProfile]
]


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
    make_resource_authorizer: MakeAuthorizer,
    dev_owner: DeveloperActor,
    actual: AccessLevel | None,
    minimum: AccessLevel,
    allowed: bool,
) -> None:
    authorizer = make_resource_authorizer(actual)

    assert authorizer.allows(dev_owner.profile, uuid4(), minimum) is allowed


def test_require_action_uses_the_supplied_policy(
    make_resource_authorizer: MakeAuthorizer, dev_owner: DeveloperActor
) -> None:
    authorizer = make_resource_authorizer(AccessLevel.EDIT)
    resource_id = uuid4()

    authorizer.require_action(
        dev_owner.profile,
        resource_id,
        DeveloperQuestionAction.UPDATE,
        policy=DeveloperQuestionPolicy(),
    )

    with pytest.raises(ResourceAccessDenied, match="Requires full access"):
        authorizer.require_action(
            dev_owner.profile,
            resource_id,
            DeveloperCollectionAction.UPDATE,
            policy=DeveloperCollectionPolicy(),
        )
