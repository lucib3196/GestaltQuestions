from enum import StrEnum
from uuid import UUID

from backend.developer.model import DeveloperProfile
from backend.resources.access.access import AccessManager
from backend.resources.authorizer.authorizer import (
    ResourceAccessPolicy,
    ResourceAuthorizer,
)
from backend.resources.models import AccessLevel, ResourceType
from backend.resources.repository.repositories import ResourceRepository


class QuestionAction(StrEnum):
    """Actions supported by the question access policy."""

    VIEW = "view"
    COPY = "copy"
    UPDATE = "update"
    DELETE = "delete"
    READ_FILE = "read_file"
    WRITE_FILE = "write_file"
    DELETE_FILE = "delete_file"
    RENAME_FILE = "rename_file"
    UPLOAD_FILES = "upload_files"
    DOWNLOAD = "download"


QuestionPolicy = ResourceAccessPolicy[QuestionAction](
    view_action=QuestionAction.VIEW,
    edit_action=QuestionAction.UPDATE,
    delete_action=QuestionAction.DELETE,
    required_levels={
        # DATABASE FOCUSED
        QuestionAction.VIEW: AccessLevel.VIEW,
        QuestionAction.COPY: AccessLevel.VIEW,
        QuestionAction.UPDATE: AccessLevel.EDIT,
        QuestionAction.DELETE: AccessLevel.FULL,
        # FileManagement Focused
        QuestionAction.READ_FILE: AccessLevel.VIEW,
        QuestionAction.WRITE_FILE: AccessLevel.EDIT,
        QuestionAction.DELETE_FILE: AccessLevel.EDIT,
        QuestionAction.RENAME_FILE: AccessLevel.EDIT,
        QuestionAction.UPLOAD_FILES: AccessLevel.EDIT,
        # GENERAL
        QuestionAction.DOWNLOAD: AccessLevel.VIEW,
    },
)


class QuestionAccessResolver:
    """Resolve ownership and direct grants for questions."""

    def __init__(
        self,
        resources: ResourceRepository,
        grants: AccessManager[DeveloperProfile],
    ) -> None:
        """Configure the resource and direct-grant lookups."""
        self._resources = resources
        self._grants = grants

    def resolve_access_level(
        self, actor: DeveloperProfile, resource_id: UUID
    ) -> AccessLevel | None:
        """Return the actor's access level for this question."""
        resource = self._resources.get(resource_id)
        if resource is None or resource.type != ResourceType.QUESTION:
            return None
        if resource.owner_id == actor.id:
            return AccessLevel.OWNER

        grant = self._grants.get(actor, resource_id)
        return grant.access_level if grant is not None else None


class QuestionAuthorizer(ResourceAuthorizer[DeveloperProfile, QuestionAction]):
    """Authorize question actions using the question access policy."""

    def __init__(
        self,
        resources: ResourceRepository,
        grants: AccessManager[DeveloperProfile],
    ) -> None:
        """Bind the question policy and resolver."""
        super().__init__(
            access=QuestionAccessResolver(resources, grants),
            policy=QuestionPolicy,
        )
