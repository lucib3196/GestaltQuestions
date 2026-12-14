from collections.abc import Sequence

from pydantic import ValidationError

from backend.runtime.exceptions import (
    ConfigurationError,
    InvalidEntryError,
    InvalidFilePayloadError,
    RuntimeResolutionError,
)
from backend.runtime.model import RuntimeConfigSource, RuntimeLanguage
from backend.runtime.schema import QuestionRuntimeCreate, RunTimeConfig
from backend.storage import FilePayload
from typing import List


class RuntimeResolver:
    """Discover and select runtimes from a saved question's files."""

    def discover(self, files: Sequence[FilePayload]) -> List[QuestionRuntimeCreate]:
        files_by_name = {file.filename: file for file in files}
        if len(files_by_name) != len(files):
            raise InvalidFilePayloadError("Question files contain duplicate filenames.")

        config_file = files_by_name.get("config.json")
        if config_file is not None:
            runtimes = self._from_config(config_file)
        else:
            runtimes = self._from_conventions(files_by_name)
        self._validate_runtimes(runtimes, set(files_by_name))
        enabled = [runtime for runtime in runtimes if runtime.enabled]
        # A single enabled runtime is unambiguous.
        if len(enabled) == 1:
            enabled[0].is_default = True
        return runtimes

    def resolve(
        self,
        files: Sequence[FilePayload],
        *,
        language: RuntimeLanguage | None = None,
    ):
        available = [runtime for runtime in self.discover(files) if runtime.enabled]
        if language is not None:
            for runtime in available:
                if runtime.language == language:
                    return runtime

            raise RuntimeResolutionError(
                f"No enabled runtime is available for '{language}'."
            )
        if not available:
            raise RuntimeResolutionError(
                "This adaptive question has no enabled runtime. "
                "Include server.py, server.js, or a runtime configuration."
            )
        for runtime in available:
            if runtime.is_default:
                return runtime
        languages = ", ".join(runtime.language.value for runtime in available)
        raise RuntimeResolutionError(
            f"Multiple runtimes are available: {languages}. "
            "Choose a default in config.json or request a language."
        )

    def _from_config(self, file: FilePayload) -> List[QuestionRuntimeCreate]:
        """Parse explicit configuration, preserving its runtime settings."""
        try:
            if isinstance(file.content, (str, bytes, bytearray)):
                config = RunTimeConfig.model_validate_json(file.content)
            else:
                config = RunTimeConfig.model_validate(file.content)
        except ValidationError as error:
            raise ConfigurationError(
                f"Invalid runtime configuration in config.json: {error}"
            ) from error

        return [
            QuestionRuntimeCreate(
                **runtime.model_dump(),
                source=RuntimeConfigSource.CONFIG_FILE,
            )
            for runtime in config.runtimes
        ]

    def _from_conventions(
        self,
        filenames: Sequence[str] | dict[str, FilePayload],
    ) -> List[QuestionRuntimeCreate]:
        conventions = (
            (RuntimeLanguage.PYTHON, "server.py"),
            (RuntimeLanguage.JAVASCRIPT, "server.js"),
        )

        return [
            QuestionRuntimeCreate(
                language=language,
                entry=entry,
                func_name="generate",
                source=RuntimeConfigSource.INFERRED,
            )
            for language, entry in conventions
            if entry in filenames
        ]

    def _validate_runtimes(
        self,
        runtimes: Sequence[QuestionRuntimeCreate],
        filenames: set[str],
    ) -> None:
        """Check language uniqueness, enabled entries, and default selection."""
        languages = [runtime.language for runtime in runtimes]

        if len(languages) != len(set(languages)):
            raise ConfigurationError("Configure at most one runtime per language.")

        enabled = [runtime for runtime in runtimes if runtime.enabled]

        if sum(runtime.is_default for runtime in enabled) > 1:
            raise ConfigurationError("Configure at most one enabled default runtime.")

        for runtime in enabled:
            if runtime.entry not in filenames:
                raise InvalidEntryError(
                    f"Runtime entry '{runtime.entry}' was not found "
                    "in the question files."
                )

            if not runtime.func_name.strip():
                raise ConfigurationError(
                    f"Runtime '{runtime.language}' needs a function name."
                )


if __name__ == "__main__":
    resolver = RuntimeResolver()

    files = [
        FilePayload(
            filename="server.py",
            content="def generate(): return {'params': {'length': 4}}",
        ),
    ]

    runtime = resolver.resolve(files)
