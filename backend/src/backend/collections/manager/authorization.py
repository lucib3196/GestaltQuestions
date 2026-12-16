from enum import StrEnum

from backend.developer.model import DeveloperProfile
from backend.resources import (
    AccessLevel,
    AccessManager,
    ResourceAccessPolicy,
    ResourceAuthorizer,
    ResourceType,
)
from backend.resources.repository.repositories import ResourceRepository
from backend.resources.resolvers.direct_access import DirectResourceAccessResolver


class CollectionAction(StrEnum):
    """Actions supported by the collection access policy."""

    VIEW = "view"
    CREATE_CHILD = "create_child"
    UPDATE = "update"
    DELETE = "delete"
    ADD_QUESTION = "add_question"
    REMOVE_QUESTION = "remove_question"
    SHARE = "share"


CollectionPolicy = ResourceAccessPolicy[CollectionAction](
    view_action=CollectionAction.VIEW,
    edit_action=CollectionAction.UPDATE,
    delete_action=CollectionAction.DELETE,
    required_levels={
        CollectionAction.VIEW: AccessLevel.VIEW,
        CollectionAction.ADD_QUESTION: AccessLevel.EDIT,
        CollectionAction.REMOVE_QUESTION: AccessLevel.EDIT,
        CollectionAction.UPDATE: AccessLevel.FULL,
        CollectionAction.CREATE_CHILD: AccessLevel.FULL,
        CollectionAction.SHARE: AccessLevel.OWNER,
        CollectionAction.DELETE: AccessLevel.OWNER,
    },
    allow_published_view=True,
)


class CollectionAuthorizer(ResourceAuthorizer[DeveloperProfile, CollectionAction]):
    """Authorize collection operations using ownership and direct grants."""

    def __init__(
        self,
        resources: ResourceRepository,
        grants: AccessManager[DeveloperProfile],
    ) -> None:
        """Bind the collection policy and direct access resolver."""
        super().__init__(
            access=DirectResourceAccessResolver(
                resources, grants, resource_type=ResourceType.COLLECTION
            ),
            policy=CollectionPolicy,
        )
