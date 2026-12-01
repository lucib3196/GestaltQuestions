from collections.abc import Sequence
from contextlib import ExitStack
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session

from backend.collections.exceptions import QuestionCollectionOperationError
from backend.collections.manager.authorization import (
    CollectionAction,
    CollectionAuthorizer,
)
from backend.collections.models import (
    QuestionCollection,
    QuestionCollectionCreate,
    QuestionCollectionLink,
    QuestionCollectionUpdate,
)
from backend.collections.repository.collections import CollectionRepository
from backend.developer import DeveloperProfile
from backend.question import Question
from backend.resources.exceptions import ResourceAccessDenied
from backend.resources.manager.manager import ResourceManager
from backend.resources.models import Resource, ResourceStatus, ResourceType, utc_now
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
        self._collections = repository

    def get(
        self, actor: DeveloperProfile | None, resource_id: UUID
    ) -> tuple[Resource, QuestionCollection]:
        """Read a published collection or authorize a private collection read."""
        with self._rollback_on_error():
            resource = self._require_resource(resource_id)
            if resource.status == ResourceStatus.PUBLISHED:
                return resource, self._require_record(resource_id)
            if actor is None:
                raise ResourceAccessDenied(
                    "Collection view access required", resource_id=str(resource_id)
                )
            return self._load(actor, resource_id, "view")

    def get_questions_in_collection(
        self, actor: DeveloperProfile, collection_id: UUID
    ) -> Sequence[Question]:
        """List linked questions after checking collection view access."""
        with self._rollback_on_error():
            self._load(actor, collection_id, action=CollectionAction.VIEW)
            return self._collections.get_questions_in_collection(collection_id)

    def add_question(
        self, actor: DeveloperProfile, collection_id: UUID, question_id: UUID
    ) -> QuestionCollectionLink:
        """Add a question after checking permission to add members."""
        try:
            with self._rollback_on_error():
                self._load(actor, collection_id, action=CollectionAction.ADD_QUESTION)
                link = self._collections.add_question(collection_id, question_id)
                self._session.commit()
                return link
        except SQLAlchemyError as exc:
            raise QuestionCollectionOperationError(
                "add question to",
                f"question {question_id}, collection {collection_id}",
            ) from exc

    def remove_question(
        self, actor: DeveloperProfile, collection_id: UUID, question_id: UUID
    ) -> bool:
        """Remove a question after checking permission to remove members."""
        try:
            with self._rollback_on_error():
                self._load(
                    actor, collection_id, action=CollectionAction.REMOVE_QUESTION
                )
                removed = self._collections.remove_question(collection_id, question_id)
                if removed:
                    self._session.commit()
                return removed
        except SQLAlchemyError as exc:
            raise QuestionCollectionOperationError(
                "remove question from",
                f"question {question_id}, collection {collection_id}",
            ) from exc

    def stage_edit(
        self,
        resource: Resource | None,
        record: QuestionCollection,
        update: QuestionCollectionUpdate | None,
        *,
        status: ResourceStatus | None,
    ) -> None:
        """Advance the shared timestamp for collection metadata changes."""
        super().stage_edit(resource, record, update, status=status)
        if (
            resource is not None
            and update is not None
            and self._session.is_modified(record)
        ):
            resource.updated_at = utc_now()

    def stage_delete(
        self,
        resource: Resource | None,
        record: QuestionCollection,
        recovery: ExitStack,
    ) -> None:
        """Stage deletion of the collection subtree and its shared resources."""
        pending = list(record.children)
        seen = {record.id}
        descendants: list[Resource] = []

        while pending:
            child = pending.pop()
            if child.id in seen:
                continue
            seen.add(child.id)
            pending.extend(child.children)

            child_resource = self._get_resource(child.id)
            if child_resource is None:
                continue
            if resource is None or child_resource.owner_id != resource.owner_id:
                raise ResourceAccessDenied(
                    "Cannot delete a collection owned by another developer",
                    resource_id=str(child.id),
                )
            descendants.append(child_resource)

        super().stage_delete(resource, record, recovery)
        for child_resource in descendants:
            self._resources.delete(child_resource)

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
