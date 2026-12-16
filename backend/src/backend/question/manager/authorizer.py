from enum import StrEnum

from backend.developer.model import DeveloperProfile
from backend.resources import AccessLevel, ResourceAccessPolicy, ResourceAuthorizer
from backend.resources.authorizer.authorizer import AccessLevelResolver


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
    allow_published_view=True,
)


class QuestionAuthorizer(ResourceAuthorizer[DeveloperProfile, QuestionAction]):
    """Authorize question actions using the question access policy."""

    def __init__(
        self,
        access: AccessLevelResolver[DeveloperProfile],
    ) -> None:
        """Bind the question policy and permission resolver."""
        super().__init__(
            access=access,
            policy=QuestionPolicy,
        )
