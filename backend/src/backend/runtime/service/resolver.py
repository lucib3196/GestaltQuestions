"""Discover conventional runtimes and validate generator settings."""

from collections.abc import Container, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath

from backend.runtime.configuration import (
    RuntimeConfig,
    RuntimeConfigCreate,
    RuntimeConfigSource,
    RuntimeEntryPoint,
    RuntimeLanguage,
)
from backend.runtime.exceptions import (
    ConfigurationError,
    InvalidEntryError,
    InvalidFilePayloadError,
)


@dataclass(frozen=True)
class RuntimeConvention:
    """Define the conventional entry filename for a language."""

    entry: str

    @property
    def extension(self) -> str:
        """Derive the required generator suffix from the conventional filename."""
        return PurePosixPath(self.entry).suffix


_CONVENTIONS = {
    RuntimeLanguage.PYTHON: RuntimeConvention(entry="server.py"),
    RuntimeLanguage.JAVASCRIPT: RuntimeConvention(entry="server.js"),
}


class RuntimeResolver:
    """Discover runtimes and validate saved or temporary generator settings."""

    @staticmethod
    def discover_runtimes(filenames: Sequence[str]) -> list[RuntimeConfigCreate]:
        """Discover available runtimes using conventional entry filenames."""
        names = RuntimeResolver._validate_filenames(filenames)

        runtimes = [
            RuntimeConfigCreate(
                language=language,
                entry=conv.entry,
                source=RuntimeConfigSource.INFERRED,
            )
            for language, conv in _CONVENTIONS.items()
            if conv.entry in names
        ]
        if len(runtimes) == 1:
            runtimes[0].is_default = True
        return runtimes

    @staticmethod
    def validate_configurations(
        configurations: Sequence[RuntimeConfig], filenames: Sequence[str]
    ) -> None:
        """Validate language uniqueness, enabled defaults, and generator entries."""
        names = RuntimeResolver._validate_filenames(filenames)

        languages = [runtime.language for runtime in configurations]
        if len(languages) != len(set(languages)):
            raise ConfigurationError("Configure at most one runtime per language.")

        enabled = [runtime for runtime in configurations if runtime.enabled]
        if sum(runtime.is_default for runtime in enabled) > 1:
            raise ConfigurationError("Configure at most one enabled default runtime.")
        for runtime in enabled:
            RuntimeResolver.validate_entry_point(runtime, names)

    @staticmethod
    def validate_entry_point(
        runtime: RuntimeEntryPoint, filenames: Container[str]
    ) -> None:
        """Check that the entry exists, matches its language and names a function."""
        if runtime.entry not in filenames:
            raise InvalidEntryError(
                f"Runtime entry '{runtime.entry}' was not found in the question files."
            )

        extension = _CONVENTIONS[runtime.language].extension
        if PurePosixPath(runtime.entry).suffix != extension:
            raise InvalidEntryError(
                f"Runtime entry '{runtime.entry}' must have the '{extension}' "
                f"extension for language '{runtime.language}'."
            )

        if not runtime.func_name.strip():
            raise ConfigurationError(
                f"Runtime '{runtime.language}' needs a function name."
            )

    @staticmethod
    def _validate_filenames(filenames: Sequence[str]) -> set[str]:
        """Reject duplicate filenames and return a set for membership checks."""
        names = set(filenames)
        if len(names) != len(filenames):
            raise InvalidFilePayloadError("Question files contain duplicate filenames.")
        return names
