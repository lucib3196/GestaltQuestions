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
        self._collections = repository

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
                self._load(actor, collection_id, action=CollectionAction.REMOVE_QUESTION)
                removed = self._collections.remove_question(collection_id, question_id)
                if removed:
                    self._session.commit()
                return removed
        except SQLAlchemyError as exc:
            raise QuestionCollectionOperationError(
                "remove question from",
                f"question {question_id}, collection {collection_id}",
            ) from exc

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
