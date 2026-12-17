from contextlib import ExitStack
from typing import Any, override
from uuid import UUID

from sqlmodel import Session

from backend.core import logger
from backend.developer import DeveloperProfile, DeveloperProfileError
from backend.question.manager.authorizer import QuestionAction, QuestionAuthorizer
from backend.question.manager.exceptions import (
    QuestionCreationError,
    QuestionManagerException,
)
from backend.question.models import Question, QuestionCreate, QuestionUpdate
from backend.question.repository import QuestionRepository
from backend.question.storage import (
    QuestionStorage,
    QuestionStorageException,
    StorageDirectoryNotFoundError,
)
from backend.resources import (
    Resource,
    ResourceAction,
    ResourceManager,
    ResourceStatus,
    ResourceType,
)
from backend.resources.exceptions import ResourceNotFound
from backend.resources.repository import ResourceRepository
from backend.storage import FilePayload
from backend.utils import safe_dir_name


class QuestionManager(
    ResourceManager[
        DeveloperProfile,
        Question,
        QuestionCreate,
        QuestionUpdate,
        QuestionAction,
    ]
):
    """Manage questions and their files through the shared resource lifecycle."""

    _resources: ResourceRepository

    def __init__(
        self,
        session: Session,
        storage: QuestionStorage,
        repository: QuestionRepository,
        resources: ResourceRepository,
        authorizer: QuestionAuthorizer,
    ) -> None:
        """Configure question persistence, storage, and authorization."""
        super().__init__(
            session=session,
            resources=resources,
            records=repository,
            authorizer=authorizer,
            resource_type=ResourceType.QUESTION,
        )
        self._questions = repository
        self.storage = storage

    def get_details(
        self, actor: DeveloperProfile | None, resource_id: UUID
    ) -> tuple[Resource, Question]:
        """Allow published details without granting access to other operations."""
        with self._rollback_on_error():
            resource = self._resources.get_for_authorization(resource_id)
            if resource is None or resource.type != self._resource_type:
                raise ResourceNotFound(str(resource_id))
            if resource.status != ResourceStatus.PUBLISHED:
                self._authorizer.require(actor, resource_id, ResourceAction.VIEW)
            return resource, self._require_record(resource_id)

    async def create_with_files(
        self, actor: DeveloperProfile, payload: QuestionCreate, files: list[FilePayload]
    ) -> tuple[Resource, Question]:
        """Create a question and remove its uploaded files if the commit fails."""
        saved_files: list[str] = []
        try:
            with self._rollback_on_error():
                resource, question = self._create_records(actor, payload)
                saved_files = await self.storage.save_files(question, files)
                self._session.commit()
            return resource, question
        except Exception as error:
            rollback_error = self.storage.cleanup_saved_files(saved_files)
            if rollback_error is not None:
                logger.warning(
                    "Failed to remove uploaded question files: %s", rollback_error
                )
            if isinstance(
                error,
                (
                    DeveloperProfileError,
                    QuestionManagerException,
                    QuestionStorageException,
                ),
            ):
                raise
            raise QuestionCreationError(
                "database or storage error", str(error)
            ) from error

    def edit(
        self,
        actor: DeveloperProfile,
        resource_id: UUID,
        update: QuestionUpdate | None = None,
        *,
        status: ResourceStatus | None = None,
    ) -> tuple[Resource, Question]:
        """Apply an explicit status override through the standard update policy."""
        payload = update if update is not None else QuestionUpdate()
        if status is not None:
            payload = payload.model_copy(update={"status": status})
        return self.update(actor, resource_id, payload)

    async def list_files(self, actor: DeveloperProfile, question_id: UUID) -> list[str]:
        """List the paths of files the developer can read for a question."""
        _, question = self._load_authorized(
            actor, question_id, action=QuestionAction.READ_FILE
        )
        return await self.storage.list_file_paths(question)

    async def read_all_files(
        self, actor: DeveloperProfile, question_id: UUID
    ) -> list[FilePayload]:
        """Read all question files with their names and content."""
        _, question = self._load_authorized(
            actor, question_id, action=QuestionAction.READ_FILE
        )
        return await self.storage.load_files(question)

    async def read_file(
        self, actor: DeveloperProfile, question_id: UUID, filename: str
    ) -> bytes | None:
        """Read the bytes of a named question file."""
        _, question = self._load_authorized(
            actor, question_id, action=QuestionAction.READ_FILE
        )
        return await self.storage.read_file_bytes(question, filename)

    async def write_file(
        self, actor: DeveloperProfile, question_id: UUID, filename: str, data: Any
    ) -> str:
        """Write or replace a named question file."""
        _, question = self._load_authorized(
            actor, question_id, action=QuestionAction.WRITE_FILE
        )
        return await self.storage.write_file(question, filename, data)

    async def delete_file(
        self, actor: DeveloperProfile, question_id: UUID, filename: str
    ) -> None:
        """Delete a named question file."""
        _, question = self._load_authorized(
            actor, question_id, action=QuestionAction.DELETE_FILE
        )
        await self.storage.delete_file(question, filename)

    async def rename_file(
        self,
        actor: DeveloperProfile,
        question_id: UUID,
        old_filename: str,
        new_filename: str,
    ) -> str:
        """Rename a question file and return its new storage path."""
        _, question = self._load_authorized(
            actor, question_id, action=QuestionAction.RENAME_FILE
        )
        return await self.storage.rename_file(question, old_filename, new_filename)

    async def upload_files(
        self, actor: DeveloperProfile, question_id: UUID, files: list[FilePayload]
    ) -> list[str]:
        """Upload a batch of question files and return their storage paths."""
        _, question = self._load_authorized(
            actor, question_id, action=QuestionAction.UPLOAD_FILES
        )
        return await self.storage.save_files(question, files)

    # Abstract hook implementations

    @override
    def _build_record(
        self, actor: DeveloperProfile, resource_id: UUID, payload: QuestionCreate
    ) -> Question:
        """Build the question and assign its storage location before persistence."""
        if not actor.storage_path:
            raise DeveloperProfileError(
                "retrieve storage path",
                str(actor.id),
                "Developer profile storage path is not set",
            )
        question = self._questions.create_record(payload, resource_id=resource_id)
        question.storage_path = self._build_storage_path(
            actor.storage_path, question.title, resource_id
        )
        if payload.status is not None:
            self._require_resource(resource_id).status = payload.status
        return question

    @override
    def _update_record(
        self, resource: Resource, record: Question, payload: QuestionUpdate
    ) -> None:
        """Apply changes to question metadata, relationships, and shared status."""
        if payload.status is not None:
            resource.status = payload.status
        self._questions.edit(record, payload)

    @override
    def _delete_records(
        self, resource: Resource, record: Question, recovery: ExitStack
    ) -> None:
        """Remove stored files and both rows within the deletion transaction."""
        self._remove_stored_files(record, recovery)
        super()._delete_records(resource, record, recovery)

    # Private helpers

    def _remove_stored_files(self, record: Question, recovery: ExitStack) -> None:
        """Remove stored files and register recovery if deletion fails."""
        path = record.storage_path
        if not path:
            return
        try:
            snapshot = self.storage.snapshot_directory(path)
        except StorageDirectoryNotFoundError:
            return
        recovery.callback(self._restore_deleted_files, path, snapshot)
        self.storage.delete_directory(path)

    def _restore_deleted_files(self, path: str, snapshot: list[FilePayload]) -> None:
        """Restore the stored files after a failed question deletion."""
        try:
            self.storage.restore_snapshot(path, snapshot)
        except QuestionStorageException:
            logger.exception("Failed to restore question files at %s", path)

    # Static methods

    @staticmethod
    def _build_storage_path(
        base_path: str, title: str | None, question_id: UUID
    ) -> str:
        """Build the storage directory for a question."""
        slug = safe_dir_name(title or "Untitled Question", max_length=80)
        return f"{base_path.rstrip('/')}/questions/{slug}_{str(question_id)[:8]}/"
