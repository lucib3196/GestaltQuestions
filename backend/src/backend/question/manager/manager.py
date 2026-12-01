from contextlib import ExitStack
from typing import Any
from uuid import UUID

from sqlmodel import Session

from backend.core import logger
from backend.developer import DeveloperProfile, DeveloperProfileError
from backend.question.manager.authorizer import QuestionAction, QuestionAuthorizer
from backend.question.manager.exceptions import (
    QuestionCreationError,
    QuestionManagerException,
)
from backend.question.models import Question
from backend.question.repository import QuestionRepository
from backend.question.schema import QuestionCreate, QuestionUpdate, Status
from backend.question.storage import (
    QuestionStorage,
    QuestionStorageException,
    StorageDirectoryNotFoundError,
)
from backend.resources.manager.manager import ResourceManager
from backend.resources.models import Resource, ResourceStatus, ResourceType
from backend.resources.repository.repositories import ResourceRepository
from backend.storage import FileData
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

    # Public methods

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

    def stage_create(
        self,
        actor: DeveloperProfile,
        payload: QuestionCreate,
        *,
        resource_id: UUID | None = None,
    ) -> tuple[Resource, Question]:
        """Stage question metadata while leaving commit and rollback to the caller."""
        if not actor.storage_path:
            raise DeveloperProfileError(
                "retrieve storage path",
                str(actor.id),
                "Developer profile storage path is not set",
            )
        resource, question = super().stage_create(
            actor, payload, resource_id=resource_id
        )
        question.storage_path = self._build_storage_path(
            actor.storage_path, question.title, resource.id
        )
        question.created_by_id = actor.id
        question.status = payload.status or Status.DRAFT
        resource.status = ResourceStatus(question.status.value)
        self._session.flush()
        return resource, question

    async def create_with_files(
        self, actor: DeveloperProfile, payload: QuestionCreate, files: list[FileData]
    ) -> tuple[Resource, Question]:
        """Create a question and remove its uploaded files if the commit fails."""
        saved_files: list[str] = []
        try:
            with self._rollback_on_error():
                resource, question = self.stage_create(actor, payload)
                saved_files = await self.storage.upload_files(question, files)
                self._session.commit()
            return resource, question
        except Exception as error:
            rollback_error = self.storage.rollback_saved_files(saved_files)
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
        """Authorize an edit and keep question and resource statuses in sync."""
        if status is not None:
            update = (update or QuestionUpdate()).model_copy(
                update={"status": Status(status.value)}
            )
        elif update is not None and update.status is not None:
            status = ResourceStatus(update.status.value)
        return super().edit(actor, resource_id, update, status=status)

    async def list_files(self, actor: DeveloperProfile, question_id: UUID) -> list[str]:
        """List the paths of files the developer can read for a question."""
        _, question = self._load(actor, question_id, action=QuestionAction.READ_FILE)
        return await self.storage.list_files(question)

    async def read_all_files(
        self, actor: DeveloperProfile, question_id: UUID
    ) -> list[FileData]:
        """Read all question files with their names and content."""
        _, question = self._load(actor, question_id, action=QuestionAction.READ_FILE)
        return await self.storage.read_all_files(question)

    async def read_file(
        self, actor: DeveloperProfile, question_id: UUID, filename: str
    ) -> bytes | None:
        """Read the bytes of a named question file."""
        _, question = self._load(actor, question_id, action=QuestionAction.READ_FILE)
        return await self.storage.read_file(question, filename)

    async def write_file(
        self, actor: DeveloperProfile, question_id: UUID, filename: str, data: Any
    ) -> str:
        """Write or replace a named question file."""
        _, question = self._load(actor, question_id, action=QuestionAction.WRITE_FILE)
        return await self.storage.write_file(question, filename, data)

    async def delete_file(
        self, actor: DeveloperProfile, question_id: UUID, filename: str
    ) -> None:
        """Delete a named question file."""
        _, question = self._load(actor, question_id, action=QuestionAction.DELETE_FILE)
        await self.storage.delete_file(question, filename)

    async def rename_file(
        self,
        actor: DeveloperProfile,
        question_id: UUID,
        old_filename: str,
        new_filename: str,
    ) -> str:
        """Rename a question file and return its new storage path."""
        _, question = self._load(actor, question_id, action=QuestionAction.RENAME_FILE)
        return await self.storage.rename_file(question, old_filename, new_filename)

    async def upload_files(
        self, actor: DeveloperProfile, question_id: UUID, files: list[FileData]
    ) -> list[str]:
        """Upload a batch of question files and return their storage paths."""
        _, question = self._load(actor, question_id, action=QuestionAction.UPLOAD_FILES)
        return await self.storage.upload_files(question, files)

    # Abstract hook implementations

    def _build_record(self, resource_id: UUID, payload: QuestionCreate) -> Question:
        """Build a question that uses the shared resource ID."""
        question = self._questions.create_record(payload)
        question.id = resource_id
        return question

    def _apply_update(self, record: Question, update: QuestionUpdate) -> None:
        """Apply question metadata and relationship changes in place."""
        self._questions.edit(record, update)

    def _cleanup_record(self, record: Question, recovery: ExitStack) -> None:
        """Remove stored files and register recovery if deletion fails."""
        path = record.storage_path
        if not path:
            return
        try:
            snapshot = self.storage.snapshot_dir(path)
        except StorageDirectoryNotFoundError:
            return
        recovery.callback(self._restore_deleted_files, path, snapshot)
        self.storage.delete_dir(path)

    # Private helpers

    def _restore_deleted_files(self, path: str, snapshot: list[FileData]) -> None:
        """Restore the stored files after a failed question deletion."""
        try:
            self.storage.restore_files(path, snapshot)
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
