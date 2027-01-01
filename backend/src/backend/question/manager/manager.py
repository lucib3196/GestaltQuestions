from collections.abc import AsyncIterator, Iterator, Sequence
from contextlib import ExitStack, asynccontextmanager, contextmanager
from pathlib import PurePosixPath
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
    FileOperationError,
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
from backend.runtime import (
    InvalidFilePayloadError,
    RuntimeConfig,
    RuntimeLanguage,
    RuntimePrepareError,
    RuntimeSync,
)
from backend.runtime.models import QuestionRuntime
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
        runtime_sync: RuntimeSync,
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
        self._runtime_sync = runtime_sync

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
                if question.isAdaptive:
                    self._runtime_sync.sync_from_filenames(
                        resource.id, [file.filename for file in files]
                    )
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
                    RuntimePrepareError,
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
        """Write a file and discover new generators when filenames change."""
        async with self._file_change(
            actor, question_id, QuestionAction.WRITE_FILE, added=[filename]
        ) as question:
            return await self.storage.write_file(question, filename, data)

    async def delete_file(
        self, actor: DeveloperProfile, question_id: UUID, filename: str
    ) -> None:
        """Remove a file after validating the remaining runtime entries."""
        async with self._file_change(
            actor, question_id, QuestionAction.DELETE_FILE, removed=[filename]
        ) as question:
            await self.storage.delete_file(question, filename)

    async def rename_file(
        self,
        actor: DeveloperProfile,
        question_id: UUID,
        old_filename: str,
        new_filename: str,
    ) -> str:
        """Reconcile the new filenames without retargeting manual entries."""
        async with self._file_change(
            actor,
            question_id,
            QuestionAction.RENAME_FILE,
            removed=[old_filename],
            added=[new_filename],
        ) as question:
            return await self.storage.rename_file(question, old_filename, new_filename)

    async def upload_files(
        self, actor: DeveloperProfile, question_id: UUID, files: list[FilePayload]
    ) -> list[str]:
        """Upload a batch and reconcile its combined filenames once."""
        async with self._file_change(
            actor,
            question_id,
            QuestionAction.UPLOAD_FILES,
            added=[file.filename for file in files],
        ) as question:
            return await self.storage.save_files(question, files)

    # Runtime management

    async def sync_runtimes(
        self,
        actor: DeveloperProfile,
        question_id: UUID,
        *,
        overwrite_manual: bool = False,
    ) -> list[QuestionRuntime]:
        """Refresh saved runtime settings from the complete storage listing."""
        with self._runtime_change(actor, question_id) as question:
            filenames = await self.storage.list_filenames(question)
            return self._runtime_sync.sync_from_filenames(
                question_id, filenames, overwrite_manual=overwrite_manual
            )

    async def configure_runtime(
        self, actor: DeveloperProfile, question_id: UUID, configuration: RuntimeConfig
    ) -> list[QuestionRuntime]:
        """Save a manual entry for one language."""
        with self._runtime_change(actor, question_id) as question:
            filenames = await self.storage.list_filenames(question)
            return self._runtime_sync.configure_runtime(
                question_id, configuration, filenames
            )

    async def replace_runtime_configurations(
        self,
        actor: DeveloperProfile,
        question_id: UUID,
        configurations: Sequence[RuntimeConfig],
    ) -> list[QuestionRuntime]:
        """Replace all runtime settings or clear them with an empty sequence."""
        with self._runtime_change(actor, question_id) as question:
            filenames = (
                await self.storage.list_filenames(question) if configurations else []
            )
            return self._runtime_sync.replace_configurations(
                question_id, configurations, filenames
            )

    def set_default_runtime(
        self, actor: DeveloperProfile, question_id: UUID, language: RuntimeLanguage
    ) -> list[QuestionRuntime]:
        """Select an enabled generator without changing its source."""
        with self._runtime_change(actor, question_id):
            return self._runtime_sync.set_default(question_id, language)

    async def reset_runtime(
        self, actor: DeveloperProfile, question_id: UUID, language: RuntimeLanguage
    ) -> list[QuestionRuntime]:
        """Restore the conventional entry for one language."""
        with self._runtime_change(actor, question_id) as question:
            filenames = await self.storage.list_filenames(question)
            return self._runtime_sync.reset_to_inferred(
                question_id, language, filenames
            )

    # Subtype operations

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
    def _update_record(self, record: Question, payload: QuestionUpdate) -> None:
        """Apply question metadata and relationship changes."""
        becoming_adaptive = not record.isAdaptive and payload.isAdaptive
        self._questions.edit(record, payload)
        if becoming_adaptive and record.storage_path:
            try:
                paths = self.storage.list_storage_file_paths(record.storage_path)
            except StorageDirectoryNotFoundError:
                # A question created without files has no directory yet.
                return
            self._runtime_sync.sync_from_filenames(
                record.id, [PurePosixPath(path).name for path in paths]
            )

    @override
    def _prepare_delete(
        self, resource: Resource, record: Question, recovery: ExitStack
    ) -> Sequence[Resource]:
        """Remove stored files and register recovery callbacks."""
        self._remove_stored_files(record, recovery)
        return ()

    # Private helpers

    @contextmanager
    def _runtime_change(
        self, actor: DeveloperProfile, question_id: UUID
    ) -> Iterator[Question]:
        """Authorize and commit one explicit runtime management request."""
        with self._rollback_on_error():
            _, question = self._load_authorized(
                actor, question_id, action=QuestionAction.CONFIGURE_RUNTIMES
            )
            yield question
            self._session.commit()

    @asynccontextmanager
    async def _file_change(
        self,
        actor: DeveloperProfile,
        question_id: UUID,
        action: QuestionAction,
        *,
        added: Sequence[str] = (),
        removed: Sequence[str] = (),
    ) -> AsyncIterator[Question]:
        """Validate projected filenames before writing and recover files on failure."""
        with ExitStack() as recovery, self._rollback_on_error():
            _, question = self._load_authorized(actor, question_id, action=action)
            if len(set(added)) != len(added):
                raise InvalidFilePayloadError(
                    "Question files contain duplicate filenames."
                )

            batch = action == QuestionAction.UPLOAD_FILES
            if not question.isAdaptive and not batch:
                yield question
                return

            try:
                current = set(await self.storage.list_filenames(question))
            except StorageDirectoryNotFoundError:
                if removed:
                    raise
                current = set()

            projected = current.difference(removed).union(added)
            sync = question.isAdaptive and projected != current
            if sync:
                self._runtime_sync.sync_from_filenames(question_id, sorted(projected))
            elif not batch:
                # A content-only write needs no runtime query, snapshot or commit.
                yield question
                return

            # A batch can overwrite earlier files before a later write fails.
            path = await self.storage.resolve_storage_path(question)
            previous = {}
            for name in current.intersection([*removed, *added]):
                content = await self.storage.read_file_bytes(question, name)
                if content is None:
                    raise FileOperationError(
                        "snapshot", name, "File no longer available"
                    )
                previous[name] = content

            for name, content in previous.items():
                recovery.callback(self._restore_file, path, name, content)
            yield question

            if sync:
                for name in projected - current:
                    recovery.callback(self._restore_file, path, name, None)
                self._session.commit()
            recovery.pop_all()

    def _restore_file(self, path: str, filename: str, content: bytes | None) -> None:
        """Restore previous bytes or remove a newly added file after a failed commit."""
        try:
            if content is None:
                self.storage.delete_storage_file(path, filename=filename)
            else:
                self.storage.write_storage_file(path, content, filename=filename)
        except Exception:
            logger.exception("Failed to recover question file %s/%s", path, filename)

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
