import pytest

from backend.resources import AccessLevel, CustomResourceAction, ResourceAccessPolicy


class Actions(CustomResourceAction):
    INSPECT = "inspect"
    REVISE = "revise"
    EXPORT = "export"
    TRANSFER = "transfer"


class Other(CustomResourceAction):
    WRITE = "write"
    OTHER = "other"


def test_correct_initialization() -> None:
    policy = ResourceAccessPolicy[Actions](
        action_type=Actions,
        actions={
            Actions.INSPECT: AccessLevel.VIEW,
            Actions.REVISE: AccessLevel.EDIT,
            Actions.EXPORT: AccessLevel.FULL,
            Actions.TRANSFER: AccessLevel.OWNER,
        },
    )
    assert policy


@pytest.mark.parametrize("actions", [Actions, Other])
def test_missing_actions(actions) -> None:
    with pytest.raises(ValueError) as exc:
        ResourceAccessPolicy[actions](
            action_type=actions,
        )
        exc.from_exc_info().match("Invalid actions")


def test_override_throws_error() -> None:
    class Override(CustomResourceAction):
        UPDATE = "update"
        VIEW = "view"

    with pytest.raises(ValueError) as exc:
        ResourceAccessPolicy[Override](
            action=Override,
            actions={
                Override.UPDATE: AccessLevel.OWNER,
                Override.VIEW: AccessLevel.OWNER,
            },
        )
        exc.from_exc_info().match("Reserved resource action")


def test_wrong_combination_of_actions() -> None:
    with pytest.raises(ValueError) as exc:
        ResourceAccessPolicy[Actions](
            action=Actions,
            actions={
                Other.WRITE: AccessLevel.OWNER,
                Other.WRITE: AccessLevel.OWNER,
            },
        )
        exc.from_exc_info().match("Reserved resource action")
