from contextlib import ExitStack
from uuid import UUID

from sqlmodel import Session

from backend.collections.manager.authorization import (
    CollectionAction,
    CollectionAuthorizer,
)
from backend.collections.models import (
    QuestionCollection,
    QuestionCollectionCreate,
    QuestionCollectionUpdate,
)
from backend.collections.repository.collections import CollectionRepository
from backend.developer import DeveloperProfile
from backend.resources.manager.manager import ResourceManager
from backend.resources.models import ResourceType
from backend.resources.repository.repositories import ResourceRepository


class CollectionManager(
    ResourceManager[
        DeveloperProfile,
        QuestionCollection,
        QuestionCollectionCreate,
        QuestionCollectionUpdate,
        CollectionAction,
    ]
):
    def __init__(
        self,
        session: Session,
        repository: CollectionRepository,
        resources: ResourceRepository,
        authorizer: CollectionAuthorizer,
    ) -> None:
        super().__init__(
            session=session,
            resources=resources,
            records=repository,
            authorizer=authorizer,
            resource_type=ResourceType.COLLECTION,
        )

    def _build_record(
        self, resource_id: UUID, payload: QuestionCollectionCreate
    ) -> QuestionCollection:
        """Build a collection that uses the shared resource ID."""
        return QuestionCollection(
            id=resource_id,
            title=payload.title,
            description=payload.description,
            customization=payload.customization.model_dump(),
        )

    def _apply_update(
        self, record: QuestionCollection, update: QuestionCollectionUpdate
    ) -> None:
        """Apply collection metadata changes to the loaded record."""
        if update.title is not None:
            record.title = update.title

        if "description" in update.model_fields_set:
            record.description = update.description

        if "customization" in update.model_fields_set:
            record.customization = (
                update.customization.model_dump()
                if update.customization is not None
                else {}
            )

    def _cleanup_record(
        self, _record: QuestionCollection, _recovery: ExitStack
    ) -> None:
        """Leave row deletion to the base manager."""
