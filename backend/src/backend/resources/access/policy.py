from collections.abc import Mapping
from enum import StrEnum

from pydantic import BaseModel

from backend.resources.models import AccessLevel


class ResourceAction(StrEnum):
    """Standard operations supported by managed resources."""

    VIEW = "view"
    UPDATE = "update"
    DELETE = "delete"


class ResourceAccessPolicy[ActionT: StrEnum](BaseModel):
    """Define the permission requirements for resource actions."""

    view: AccessLevel = AccessLevel.VIEW
    update: AccessLevel = AccessLevel.EDIT
    delete: AccessLevel = AccessLevel.FULL
    actions: Mapping[ActionT, AccessLevel]

    def required_level(
        self,
        action: ResourceAction | ActionT,
    ) -> AccessLevel:
        """Return the minimum access level for an operation."""

        match action:
            case ResourceAction.VIEW:
                return self.view
            case ResourceAction.UPDATE:
                return self.update
            case ResourceAction.DELETE:
                return self.delete
            case _:
                return self.actions[action]
