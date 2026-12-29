from backend.developer.model import DeveloperProfile
from backend.resources import (
    AccessLevel,
    AccessLevelProvider,
    CustomResourceAction,
    ResourceAccessPolicy,
    ResourceAuthorizer,
)


class QuestionAction(CustomResourceAction):
    """Actions supported by the question access policy."""

    COPY = "copy"
    READ_FILE = "read_file"
    WRITE_FILE = "write_file"
    DELETE_FILE = "delete_file"
    RENAME_FILE = "rename_file"
    UPLOAD_FILES = "upload_files"
    DOWNLOAD = "download"
    READ_RUNTIMES = "read_runtimes"
    EXECUTE = "execute"
    CONFIGURE_RUNTIMES = "configure_runtimes"


QuestionPolicy = ResourceAccessPolicy[QuestionAction](
    action_type=QuestionAction,
    actions={
        QuestionAction.COPY: AccessLevel.VIEW,
        QuestionAction.READ_FILE: AccessLevel.VIEW,
        QuestionAction.WRITE_FILE: AccessLevel.EDIT,
        QuestionAction.DELETE_FILE: AccessLevel.EDIT,
        QuestionAction.RENAME_FILE: AccessLevel.EDIT,
        QuestionAction.UPLOAD_FILES: AccessLevel.EDIT,
        QuestionAction.DOWNLOAD: AccessLevel.VIEW,
        QuestionAction.READ_RUNTIMES: AccessLevel.VIEW,
        QuestionAction.EXECUTE: AccessLevel.VIEW,
        QuestionAction.CONFIGURE_RUNTIMES: AccessLevel.EDIT,
    },
)


class QuestionAuthorizer(ResourceAuthorizer[DeveloperProfile, QuestionAction]):
    """Authorize question actions using the question access policy."""

    def __init__(
        self,
        access: AccessLevelProvider[DeveloperProfile],
    ) -> None:
        """Bind the question policy and permission provider."""
        super().__init__(
            access=access,
            policy=QuestionPolicy,
        )
