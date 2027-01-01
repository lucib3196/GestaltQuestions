from pathlib import Path, PurePosixPath
from typing import Any, Self

from google.cloud.storage.blob import Blob
from sqlmodel import Session

from backend.core import logger
from backend.question.exceptions import (
    QuestionDBError,
    QuestionNotFound,
    QuestionReadError,
)
from backend.question.models import Question
from backend.question.repository import QuestionRepository
from backend.shared import ID
from backend.storage import FilePayload, Storage
from backend.storage.filedata import guess_mime_type, normalize_filedata
from backend.utils import convert_uuid

from .exceptions import (
    FileListError,
    FileOperationError,
    FileRollbackError,
    FileSaveError,
    InvalidPathError,
    QuestionStorageException,
    StorageDirectoryNotFoundError,
    StorageOperationError,
    StoragePathNotFoundError,
)


class QuestionStorage:
    """Resolve question storage and manage question files and recovery."""

    def __init__(self, storage: Storage, repository: QuestionRepository) -> None:
        """Configure the storage adapter and question repository."""
        self.storage = storage
        self._repository = repository

    @classmethod
    def from_session(cls, storage: Storage, session: Session) -> Self:
        """Build question storage using a repository for the session."""
        return cls(storage=storage, repository=QuestionRepository(session))

    # Question operations

    async def resolve_storage_path(self, question: Question | ID) -> str:
        """Resolve a question instance or ID to its configured storage path."""
        try:
            if not isinstance(question, Question):
                question_id = convert_uuid(question)
                question = self._repository.get(question_id)
                if question is None:
                    raise QuestionNotFound(question_id)

            if question.id is None:
                raise QuestionReadError("Question instance does not have an id.")
            if not question.storage_path:
                raise StoragePathNotFoundError(str(question.id))
            return question.storage_path
        except (QuestionDBError, QuestionStorageException):
            raise
        except Exception as e:
            raise StorageOperationError("resolve_path", str(question), str(e)) from e

    async def list_file_paths(self, question: Question | ID) -> list[str]:
        """List file paths in the question's immediate storage directory."""
        try:
            storage_path = await self.resolve_storage_path(question)
            return self.list_storage_file_paths(storage_path)
        except QuestionStorageException:
            raise
        except Exception as e:
            raise FileListError(str(question), str(e)) from e

    async def list_filenames(self, question: Question | ID) -> list[str]:
        """Return filenames without loading their contents."""
        paths = await self.list_file_paths(question)
        return [PurePosixPath(path).name for path in paths]

    async def read_file_bytes(
        self, question: Question | ID, filename: str
    ) -> bytes | None:
        """Read raw bytes from a named question file, or None if missing."""
        try:
            storage_path = await self.resolve_storage_path(question)
            return self.read_storage_bytes(storage_path, filename=filename)
        except QuestionStorageException:
            raise
        except Exception as e:
            raise FileOperationError("read", filename, str(e)) from e

    async def load_files(self, question: Question | ID) -> list[FilePayload]:
        """Load normalized file records from the question's immediate directory."""
        try:
            storage_path = await self.resolve_storage_path(question)
            return self.load_storage_files(storage_path)
        except QuestionStorageException:
            raise
        except Exception as error:
            raise FileOperationError("read", str(question), str(error)) from error

    async def write_file(
        self,
        question: Question | ID,
        filename: str,
        data: Any,
    ) -> str:
        """Write data to a named file in a question's storage directory."""
        try:
            storage_path = await self.resolve_storage_path(question)
            return self.write_storage_file(storage_path, data, filename=filename)
        except QuestionStorageException:
            raise
        except Exception as e:
            raise FileOperationError("write", filename, str(e)) from e

    async def save_files(
        self,
        question: Question | ID,
        files: list[FilePayload],
    ) -> list[str]:
        """Save file records and delete written paths if a later write fails."""
        try:
            storage_path = await self.resolve_storage_path(question)
            return self._save_files_with_cleanup(storage_path, files, question)
        except QuestionStorageException:
            raise
        except Exception as e:
            raise FileOperationError("upload", str(question), str(e)) from e

    async def rename_file(
        self,
        question: Question | ID,
        old_filename: str,
        new_filename: str,
    ) -> str:
        """Rename a file in a question's storage directory."""
        try:
            storage_path = await self.resolve_storage_path(question)
            return self.rename_storage_file(
                storage_path,
                old_filename,
                new_filename,
            )
        except QuestionStorageException:
            raise
        except Exception as e:
            raise FileOperationError(
                "rename",
                f"{old_filename} -> {new_filename}",
                str(e),
            ) from e

    async def delete_file(self, question: Question | ID, filename: str) -> None:
        """Delete a named file from a question's storage directory."""
        try:
            storage_path = await self.resolve_storage_path(question)
            self.delete_storage_file(storage_path, filename=filename)
        except QuestionStorageException:
            raise
        except Exception as e:
            raise FileOperationError("delete", filename, str(e)) from e

    # Path-based storage operations

    def list_storage_file_paths(
        self, dir_path: str, *, recursive: bool = False
    ) -> list[str]:
        """List file paths under an existing storage directory."""
        normalized_path = self._require_existing_directory(dir_path)
        files = [
            str(path)
            for path in self.storage.list(normalized_path, recursive=recursive)
        ]
        logger.debug("Listed %s question files under %s", len(files), normalized_path)
        return files

    def read_storage_bytes(
        self,
        dir_path: str,
        *,
        filename: str | None = None,
    ) -> bytes | None:
        """Read raw bytes from a file path or a directory and filename."""
        if filename:
            dir_path = self._require_existing_directory(dir_path)
        file_path = self._build_file_path(dir_path, filename=filename)
        return self.storage.read(file_path)

    def load_storage_file(
        self,
        target: str,
        *,
        filename: str | None = None,
    ) -> FilePayload:
        """Load a file with its name, MIME type, and normalized content."""
        file_path = self._build_file_path(target, filename=filename)
        content = self.read_storage_bytes(file_path)
        return normalize_filedata(
            PurePosixPath(file_path).name,
            content,
            mime_type=guess_mime_type(file_path),
            text_errors="replace",
        )

    def load_storage_files(self, dir_path: str) -> list[FilePayload]:
        """Load normalized file records from a directory without recursing."""
        return [
            self.load_storage_file(file_path)
            for file_path in self.list_storage_file_paths(dir_path)
        ]

    def write_storage_file(
        self,
        dir_path: str,
        data: Any,
        *,
        filename: str | None = None,
    ) -> str:
        """Write content to a raw storage path or a named file within a directory."""
        file_path = self._build_file_path(dir_path, filename=filename)
        return self.storage.write(file_path, data)

    def write_storage_files(self, dir_path: str, files: list[FilePayload]) -> list[str]:
        """Write file records to an existing directory without failure cleanup."""
        dir_path = self._require_existing_directory(dir_path)
        return [
            self.write_storage_file(dir_path, file.content, filename=file.filename)
            for file in files
        ]

    def rename_storage_file(
        self,
        dir_path: str,
        old_filename: str,
        new_filename: str,
    ) -> str:
        """Rename a stored file by copying to the new name and deleting the old file."""
        dir_path = self._require_existing_directory(dir_path)
        old_path = self._build_file_path(dir_path, filename=old_filename)
        new_path = self._build_file_path(dir_path, filename=new_filename)

        written_path = self.storage.copy(old_path, new_path)
        try:
            self.storage.delete(old_path)
        except Exception as e:
            try:
                self.storage.delete(new_path)
            except Exception as cleanup_error:
                raise StorageOperationError(
                    "rename_file",
                    new_path,
                    (
                        "copied destination but failed to delete original "
                        f"({e}) and cleanup destination ({cleanup_error})"
                    ),
                ) from e
            raise

        return written_path

    def delete_storage_file(
        self,
        dir_path: str,
        *,
        filename: str | None = None,
    ) -> None:
        """Delete a raw storage path or a named file within a directory."""
        if filename:
            dir_path = self._require_existing_directory(dir_path)
        file_path = self._build_file_path(dir_path, filename=filename)
        self.storage.delete(file_path)

    # Directory operations

    def create_directory(self, dir_path: str) -> str:
        """Create a normalized storage directory."""
        try:
            return self.storage.create_dir(self._normalize_directory_path(dir_path))
        except QuestionStorageException:
            raise
        except Exception as e:
            raise StorageOperationError("create_dir", dir_path, str(e)) from e

    def move_to_directory(self, target: str, old: str) -> str:
        """Create the target directory and move an existing storage path into it."""
        new = self.storage.create_dir(self._normalize_directory_path(target))
        return self.storage.move(old, new)

    def delete_directory(self, storage_path: str) -> None:
        """Delete an existing storage directory and its contents."""
        try:
            normalized_path = self._require_existing_directory(storage_path)
            self.storage.delete(normalized_path)
        except QuestionStorageException:
            raise
        except Exception as e:
            raise StorageOperationError("delete_dir", storage_path, str(e)) from e

    # Recovery operations

    def snapshot_directory(self, storage_path: str) -> list[FilePayload]:
        """Recursively capture raw file contents and relative names for recovery."""
        try:
            normalized_path = storage_path.rstrip("/") + "/"
            snapshot: list[FilePayload] = []

            for file_path in self.list_storage_file_paths(
                normalized_path, recursive=True
            ):
                content = self.read_storage_bytes(file_path)
                if content is None:
                    continue
                snapshot.append(
                    FilePayload(
                        filename=self._relative_filename(normalized_path, file_path),
                        content=content,
                    )
                )

            return snapshot
        except QuestionStorageException:
            raise
        except Exception as e:
            raise StorageOperationError("snapshot_dir", storage_path, str(e)) from e

    def restore_snapshot(
        self, storage_path: str, snapshot: list[FilePayload]
    ) -> list[str]:
        """Write snapshot files into a directory, preserving other existing files."""
        restored_files: list[str] = []
        failures: list[str] = []

        try:
            self.create_directory(storage_path)
        except QuestionStorageException as e:
            raise StorageOperationError("restore_files", storage_path, str(e)) from e

        for file in snapshot:
            try:
                restored_files.append(
                    self.write_storage_file(
                        storage_path,
                        file.content,
                        filename=file.filename,
                    )
                )
            except Exception as e:
                failures.append(f"{file.filename}: {e}")

        if failures:
            raise StorageOperationError(
                "restore_files",
                storage_path,
                "; ".join(failures),
            )

        return restored_files

    def cleanup_saved_files(self, saved_files: list[str]) -> FileRollbackError | None:
        """Delete saved paths in reverse order and return any cleanup error."""
        rollback_failures: list[str] = []

        for saved_file in reversed(saved_files):
            try:
                self.delete_storage_file(saved_file)
            except Exception as e:
                rollback_failures.append(f"{saved_file}: {e}")

        if rollback_failures:
            return FileRollbackError(saved_files, rollback_failures)

        return None

    # Private helpers

    def _save_files_with_cleanup(
        self,
        storage_path: str,
        files: list[FilePayload],
        question: Question | ID,
    ) -> list[str]:
        """Save files and delete written paths if a later write fails."""
        saved_files: list[str] = []

        for file in files:
            try:
                saved_path = self.write_storage_file(
                    storage_path,
                    data=file.content,
                    filename=file.filename,
                )
                saved_files.append(saved_path)
            except Exception as e:
                rollback_error = self.cleanup_saved_files(saved_files)
                reason = str(e)
                if rollback_error is not None:
                    reason = f"{reason}; rollback failed: {rollback_error}"
                raise FileSaveError(file.filename, str(question), reason) from e

        return saved_files

    def _build_file_path(
        self,
        dir_path: str,
        *,
        filename: str | None = None,
    ) -> str:
        """Join an optional filename to a directory path."""
        if not filename:
            return dir_path.rstrip("/")
        return f"{dir_path.rstrip('/')}/{filename}"

    def _require_existing_directory(self, dir_path: str) -> str:
        """Normalize a directory path and raise if it does not exist."""
        normalized_path = self._normalize_directory_path(dir_path)
        if not self.storage.exists(normalized_path):
            raise StorageDirectoryNotFoundError(
                question_id="unknown",
                path=normalized_path,
            )
        return normalized_path

    def _normalize_directory_path(self, val: str | Path | Blob) -> str:
        """Normalize supported path values into trailing-slash storage paths."""
        if isinstance(val, str):
            return val.rstrip("/") + "/"
        if isinstance(val, Path):
            return val.as_posix().rstrip("/") + "/"
        if isinstance(val, Blob):
            if not val.name:
                raise ValueError(f"Cannot determine blob: {val}")
            return val.name.rstrip("/") + "/"
        logger.warning(
            "Cannot normalize unsupported question file path type %s",
            type(val),
        )
        raise InvalidPathError(f"Cannot normalize path: unsupported type {type(val)}")

    # Static methods

    @staticmethod
    def _relative_filename(storage_path: str, file_path: str) -> str:
        """Return a file path relative to a storage directory."""
        normalized_path = storage_path.rstrip("/") + "/"
        normalized_file = file_path.replace("\\", "/")

        if normalized_file.startswith(normalized_path):
            return normalized_file.removeprefix(normalized_path)

        return normalized_file.rsplit("/", maxsplit=1)[-1]
