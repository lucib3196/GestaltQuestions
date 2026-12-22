from collections.abc import Sequence
from typing import ClassVar

from backend.runtime.exceptions import InvalidFilePayloadError, RuntimeResolutionError
from backend.runtime.model import (
    QuestionRuntimeCreate,
    RuntimeConfigSource,
    RuntimeLanguage,
)


class RuntimeResolver:
    """Discover conventional question runtimes from filenames."""

    CONVENTIONS: ClassVar[dict[RuntimeLanguage, str]] = {
        RuntimeLanguage.PYTHON: "server.py",
        RuntimeLanguage.JAVASCRIPT: "server.js",
    }

    def discover(self, filenames: Sequence[str]) -> list[QuestionRuntimeCreate]:
        """Discover available runtimes using conventional entry filenames."""
        names = set(filenames)
        if len(names) != len(filenames):
            raise InvalidFilePayloadError("Question files contain duplicate filenames.")

        runtimes = [
            QuestionRuntimeCreate(
                language=language,
                entry=entry,
                source=RuntimeConfigSource.INFERRED,
            )
            for language, entry in self.CONVENTIONS.items()
            if entry in names
        ]
        if len(runtimes) == 1:
            runtimes[0].is_default = True
        return runtimes

    def resolve(
        self,
        filenames: Sequence[str],
        *,
        language: RuntimeLanguage | None = None,
    ) -> QuestionRuntimeCreate:
        """Select a conventional runtime by language or sole availability."""
        runtimes = self.discover(filenames)
        if language is not None:
            for runtime in runtimes:
                if runtime.language == language:
                    return runtime
            raise RuntimeResolutionError(f"No runtime is available for '{language}'.")

        if not runtimes:
            raise RuntimeResolutionError(
                "No conventional runtime found. Include server.py or server.js."
            )
        if len(runtimes) == 1:
            return runtimes[0]
        raise RuntimeResolutionError(
            "Multiple runtimes are available. Request a language."
        )
