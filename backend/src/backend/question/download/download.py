import base64
import json
from dataclasses import dataclass
from uuid import UUID

from backend.question import QuestionExportError, QuestionReadError
from backend.question.models import QuestionInfo
from backend.question.repository import QuestionRepository
from backend.question.storage import QuestionStorage
from backend.question_runtime.repository import QuestionRuntimeRepository
from backend.storage import FileData

ArchivePayload = dict[str, bytes | bytearray]


@dataclass(frozen=True)
class QuestionDownloadPayload:
    """Files and metadata for a downloadable question archive."""

    question_id: UUID
    folder_name: str
    files: ArchivePayload


class QuestionDownload:
    """Prepare downloads for a question by ID."""

    def __init__(
        self,
        storage: QuestionStorage,
        repository: QuestionRepository,
        runtime_db: QuestionRuntimeRepository,
    ) -> None:
        """Bind storage and metadata sources for downloads."""
        self._storage = storage
        self._repository = repository
        self._runtime_db = runtime_db

    async def download(self, question_id: UUID) -> QuestionDownloadPayload:
        """Collect the stored files and metadata for an archive."""
        try:
            files = await self._storage.read_all_files(question_id)
            runtimes = await self._runtime_db.list_question_runtimes(
                question_id, include_disabled=True
            )
            qinfo = self._repository.to_info(
                question_id, codelang=[runtime.language for runtime in runtimes]
            )

            payload: ArchivePayload = {}
            for file in files:
                payload[file.filename] = self.normalize_content(file)

            payload["info2.json"] = qinfo.model_dump_json().encode("utf-8")

            return QuestionDownloadPayload(
                question_id=question_id,
                folder_name=self._resolve_folder_name(qinfo),
                files=payload,
            )
        except (QuestionExportError, QuestionReadError):
            raise
        except Exception as e:
            raise QuestionExportError(
                f"Failed to prepare download for question '{question_id}': {e}"
            ) from e

    async def download_file(
        self, question_id: UUID, filename: str
    ) -> bytes | bytearray:
        """Return a matching file's download content or empty bytes."""
        try:
            files = await self._storage.read_all_files(question_id)
            matched_file = next(
                (file for file in files if file.filename == filename), None
            )
            return self.normalize_content(matched_file) if matched_file else b""

        except (QuestionExportError, QuestionReadError):
            raise
        except Exception as e:
            raise QuestionExportError(
                f"Failed to prepare download for question '{question_id}': {e}"
            ) from e

    @staticmethod
    def _resolve_folder_name(question: QuestionInfo) -> str:
        """Use the title or an ID-based fallback as the archive folder name."""
        if question.title:
            return question.title
        return f"UntitledQuestion_{str(question.id)[:5]}"

    @staticmethod
    def normalize_content(file: FileData) -> bytes | bytearray:
        """Encode normalized file content for download."""
        content = file.content

        if isinstance(content, bytes | bytearray):
            return content

        if isinstance(content, dict):
            return json.dumps(content).encode("utf-8")

        if file.mime_type.startswith("image/") and isinstance(content, str):
            try:
                decoded = base64.b64decode(content)
                try:
                    return base64.b64decode(decoded, validate=True)
                except Exception:
                    return decoded
            except Exception as e:
                raise QuestionExportError(
                    f"Failed to decode image file '{file.filename}'"
                ) from e

        if isinstance(content, str):
            return content.encode("utf-8")

        return str(content).encode("utf-8")
