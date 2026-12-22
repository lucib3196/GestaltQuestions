from collections.abc import Mapping
from enum import Enum, unique
from types import MappingProxyType
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    field_serializer,
    field_validator,
    model_validator,
)

from backend.resources.models import AccessLevel


@unique
class ResourceAction(Enum):
    """Standard operations supported by managed resources."""

    VIEW = "view"
    UPDATE = "update"
    DELETE = "delete"


class CustomResourceAction(Enum):
    """Base type for resource-specific operations."""


class ResourceAccessPolicy[ActionT: CustomResourceAction](BaseModel):
    """Define the minimum access requirements for a resource.

    Standard operations have default permission requirements.
    Resource-specific operations must explicitly define their
    required access levels.

    Policies are validated and frozen during initialization.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    # Resource-specific operations

    action_type: type[ActionT]
    actions: Mapping[ActionT, AccessLevel]

    view: AccessLevel = AccessLevel.VIEW
    update: AccessLevel = AccessLevel.EDIT
    delete: AccessLevel = AccessLevel.FULL

    def required_level(
        self,
        action: ResourceAction | ActionT,
    ) -> AccessLevel:
        """Return the minimum access level for a supported operation."""
        if action is ResourceAction.VIEW:
            return self.view

        if action is ResourceAction.UPDATE:
            return self.update

        if action is ResourceAction.DELETE:
            return self.delete

        if not isinstance(action, self.action_type):
            raise TypeError(
                f"Expected ResourceAction or {self.action_type.__name__}, "
                f"got {type(action).__name__}"
            )

        return self.actions[action]

    @model_validator(mode="after")
    def _validate_actions(self) -> Self:
        """Ensure custom actions are unique, complete, and unreserved."""
        unique(self.action_type)
        reserved = {action.value for action in ResourceAction}

        for action in self.action_type:
            if action.name in ResourceAction.__members__ or action.value in reserved:
                raise ValueError(f"Reserved resource action: {action.name}")
        expected = set(self.action_type)
        supplied = set(self.actions)
        if supplied != expected:
            missing = sorted(action.name for action in expected - supplied)
            extra = sorted(action.name for action in supplied - expected)

            raise ValueError(f"Invalid actions: missing={missing}, extra={extra}")

        return self

    @field_validator("actions")
    @classmethod
    def _freeze_actions(
        cls,
        actions: Mapping[ActionT, AccessLevel],
    ) -> Mapping[ActionT, AccessLevel]:
        """Prevent modification of configured permission requirements."""
        return MappingProxyType(dict(actions))

    # -------------------------------------------------------------------------
    # Serialization
    # -------------------------------------------------------------------------

    @field_serializer("action_type", when_used="json")
    def _action_type_name(
        self,
        action_type: type[ActionT],
    ) -> str:
        """Represent the action enum by name in JSON."""
        return action_type.__name__

    @field_serializer("actions")
    def _serialize_actions(
        self,
        actions: Mapping[ActionT, AccessLevel],
    ) -> dict[ActionT, AccessLevel]:
        """Serialize a copy of the read-only permission mapping."""
        return dict(actions)
