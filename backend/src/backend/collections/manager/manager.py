from collections.abc import Sequence
from contextlib import ExitStack
from typing import override
from uuid import UUID

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlmodel import Session

from backend.collections.exceptions import (
    QuestionAlreadyInCollectionError,
    QuestionCollectionOperationError,
)
from backend.collections.manager.authorization import (
    CollectionAction,
    CollectionAuthorizer,
)
from backend.collections.manager.contributions import CollectionContributionPolicy
from backend.collections.models import (
    Collection,
    QuestionCollectionCreate,
    QuestionCollectionLink,
    QuestionCollectionUpdate,
    Status,
)
from backend.collections.repository.collections import CollectionRepository
from backend.developer import DeveloperProfile
from backend.question import Question
from backend.resources import (
    Resource,
    ResourceAction,
    ResourceManager,
    ResourceStatus,
    ResourceType,
)
from backend.resources.exceptions import ResourceAccessDenied, ResourceNotFound
from backend.resources.models import utc_now
from backend.resources.repository import ResourceRepository


class CollectionManager(
    ResourceManager[
        DeveloperProfile,
        Collection,
        QuestionCollectionCreate,
        QuestionCollectionUpdate,
        CollectionAction,
    ]
):
    """Manage collections, their hierarchy, and their question links."""

    _resources: ResourceRepository

    def __init__(
        self,
        session: Session,
        repository: CollectionRepository,
        resources: ResourceRepository,
        authorizer: CollectionAuthorizer,
    ) -> None:
        """Bind the collection repository and authorizer."""
        super().__init__(
            session=session,
            resources=resources,
            records=repository,
            authorizer=authorizer,
            resource_type=ResourceType.COLLECTION,
        )
        self._collections = repository

    def get_details(
        self, actor: DeveloperProfile | None, resource_id: UUID
    ) -> tuple[Resource, Collection]:
        """Allow published details without granting access to other operations."""
        with self._rollback_on_error():
            resource = self._resources.get_for_authorization(resource_id)
            if resource is None or resource.type != self._resource_type:
                raise ResourceNotFound(str(resource_id))
            if resource.status != ResourceStatus.PUBLISHED:
                self._authorizer.require(actor, resource_id, ResourceAction.VIEW)
            return resource, self._require_record(resource_id)

    def edit(
        self,
        actor: DeveloperProfile,
        resource_id: UUID,
        update: QuestionCollectionUpdate | None = None,
        *,
        status: ResourceStatus | None = None,
    ) -> tuple[Resource, Collection]:
        """Apply an explicit status override through the standard update policy."""
        payload = update if update is not None else QuestionCollectionUpdate()
        if status is not None:
            payload = payload.model_copy(update={"status": Status(status.value)})
        return self.update(actor, resource_id, payload)

    def get_questions_in_collection(
        self, actor: DeveloperProfile, collection_id: UUID
    ) -> Sequence[Question]:
        """List linked questions after checking collection view access."""
        with self._rollback_on_error():
            self._load_authorized(actor, collection_id, action=ResourceAction.VIEW)
            return self._collections.get_questions_in_collection(
                collection_id, actor.id
            )

    def add_question(
        self,
        actor: DeveloperProfile,
        collection_id: UUID,
        question_id: UUID,
    ) -> QuestionCollectionLink:
        """Add a question and record owner-authorized contributions."""
        try:
            with self._rollback_on_error():
                self._load_authorized(
                    actor,
                    collection_id,
                    action=CollectionAction.ADD_QUESTION,
                )

                question = self._resources.get(question_id)
                contributor_id = CollectionContributionPolicy.contributor_id(
                    actor, question
                )

                link = self._collections.add_question(
                    collection_id,
                    question_id,
                    contributed_by_id=contributor_id,
                )
                self._session.commit()
                return link
        except SQLAlchemyError as exc:
            if (
                isinstance(exc, IntegrityError)
                and self._collections.get_question_link(collection_id, question_id)
                is not None
            ):
                collection = self._collections.get(collection_id)
                question_record = self._session.get(Question, question_id)
                raise QuestionAlreadyInCollectionError(
                    collection.title if collection is not None else str(collection_id),
                    question_record.title
                    if question_record and question_record.title
                    else str(question_id),
                ) from exc
            raise QuestionCollectionOperationError(
                "add question to",
                f"question {question_id}, collection {collection_id}",
            ) from exc

    def remove_question(
        self,
        actor: DeveloperProfile,
        collection_id: UUID,
        question_id: UUID,
    ) -> bool:
        """Allow collection editors or original contributors to remove a link."""
        try:
            with self._rollback_on_error():
                link = self._collections.get_question_link(
                    collection_id,
                    question_id,
                )
                question = self._resources.get(question_id)

                if not CollectionContributionPolicy.can_withdraw(actor, question, link):
                    self._load_authorized(
                        actor,
                        collection_id,
                        action=CollectionAction.REMOVE_QUESTION,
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

    @override
    def _build_record(
        self,
        actor: DeveloperProfile,
        resource_id: UUID,
        payload: QuestionCollectionCreate,
    ) -> Collection:
        """Build a collection that uses the shared resource ID."""
        return Collection(
            id=resource_id,
            title=payload.title,
            description=payload.description,
            customization=payload.customization.model_dump(),
        )

    @override
    def _update_record(
        self, resource: Resource, record: Collection, payload: QuestionCollectionUpdate
    ) -> None:
        """Apply collection metadata changes to the loaded record."""
        if payload.title is not None:
            record.title = payload.title

        if "description" in payload.model_fields_set:
            record.description = payload.description

        if "customization" in payload.model_fields_set:
            record.customization = (
                payload.customization.model_dump()
                if payload.customization is not None
                else {}
            )

        if payload.status is not None:
            resource.status = ResourceStatus(payload.status.value)
        if self._session.is_modified(record):
            resource.updated_at = utc_now()

    @override
    def _delete_records(
        self,
        resource: Resource,
        record: Collection,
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
            if child_resource.owner_id != resource.owner_id:
                raise ResourceAccessDenied(
                    "Cannot delete a collection owned by another developer",
                    resource_id=str(child.id),
                )
            descendants.append(child_resource)

        super()._delete_records(resource, record, recovery)
        for child_resource in descendants:
            self._resources.delete(child_resource)
