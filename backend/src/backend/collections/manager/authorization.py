from backend.developer.model import DeveloperProfile
from backend.resources import (
    AccessLevel,
    CustomResourceAction,
    DirectAccessProvider,
    ResourceAccessPolicy,
    ResourceAuthorizer,
    ResourceType,
)
from backend.resources.repository import ResourceAccessRepository, ResourceRepository


class CollectionAction(CustomResourceAction):
    """Actions supported by the collection access policy."""

    CREATE_CHILD = "create_child"
    ADD_QUESTION = "add_question"
    REMOVE_QUESTION = "remove_question"
    SHARE = "share"


CollectionPolicy = ResourceAccessPolicy[CollectionAction](
    action_type=CollectionAction,
    update=AccessLevel.FULL,
    delete=AccessLevel.OWNER,
    actions={
        CollectionAction.ADD_QUESTION: AccessLevel.EDIT,
        CollectionAction.REMOVE_QUESTION: AccessLevel.EDIT,
        CollectionAction.CREATE_CHILD: AccessLevel.FULL,
        CollectionAction.SHARE: AccessLevel.OWNER,
    },
)


class CollectionAuthorizer(ResourceAuthorizer[DeveloperProfile, CollectionAction]):
    """Authorize collection operations using ownership and direct grants."""

    def __init__(
        self,
        resources: ResourceRepository,
        grants: ResourceAccessRepository,
    ) -> None:
        """Bind the collection policy and direct access provider."""
        super().__init__(
            access=DirectAccessProvider(
                resources, grants, resource_type=ResourceType.COLLECTION
            ),
            policy=CollectionPolicy,
        )
