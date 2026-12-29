import pytest

from backend.resources import (
    AccessLevel,
    CustomResourceAction,
    ResourceAccessPolicy,
    ResourceAction,
)


class Actions(CustomResourceAction):
    INSPECT = "inspect"
    REVISE = "revise"
    EXPORT = "export"
    TRANSFER = "transfer"


class Other(CustomResourceAction):
    WRITE = "write"
    OTHER = "other"


def test_correct_initialization() -> None:
    levels = {
        Actions.INSPECT: AccessLevel.VIEW,
        Actions.REVISE: AccessLevel.EDIT,
        Actions.EXPORT: AccessLevel.FULL,
        Actions.TRANSFER: AccessLevel.OWNER,
    }
    policy = ResourceAccessPolicy[Actions](
        action_type=Actions,
        actions=levels,
    )

    assert policy.required_level(ResourceAction.VIEW) is AccessLevel.VIEW
    assert policy.required_level(ResourceAction.UPDATE) is AccessLevel.EDIT
    assert policy.required_level(ResourceAction.DELETE) is AccessLevel.FULL

    for action, expected in levels.items():
        assert policy.required_level(action) is expected


@pytest.mark.parametrize("action_type", [Actions, Other])
def test_missing_actions(
    action_type: type[CustomResourceAction],
) -> None:
    with pytest.raises(ValueError, match="Invalid actions: missing="):
        ResourceAccessPolicy(action_type=action_type, actions={})


def test_override_throws_error() -> None:
    class Override(CustomResourceAction):
        """Attempt to redefine a standard resource action."""

        UPDATE = "update"

    with pytest.raises(ValueError, match="Reserved resource action: UPDATE"):
        ResourceAccessPolicy[Override](
            action_type=Override,
            actions={Override.UPDATE: AccessLevel.OWNER},
        )


def test_wrong_combination_of_actions() -> None:
    with pytest.raises(ValueError, match="instance of Actions"):
        ResourceAccessPolicy[Actions](
            action_type=Actions,
            actions={Other.WRITE: AccessLevel.OWNER},
        )
