"""Infer conventional runtimes using only filenames."""

from collections.abc import Sequence

from backend.runtime.configuration import (
    RuntimeConfigCreate,
    RuntimeConfigSource,
    RuntimeLanguage,
)
from backend.runtime.exceptions import InvalidFilePayloadError

_CONVENTIONS = {
    RuntimeLanguage.PYTHON: "server.py",
    RuntimeLanguage.JAVASCRIPT: "server.js",
}


def discover_runtimes(filenames: Sequence[str]) -> list[RuntimeConfigCreate]:
    """Discover available runtimes using conventional entry filenames."""
    names = set(filenames)
    if len(names) != len(filenames):
        raise InvalidFilePayloadError("Question files contain duplicate filenames.")

    runtimes = [
        RuntimeConfigCreate(
            language=language,
            entry=entry,
            source=RuntimeConfigSource.INFERRED,
        )
        for language, entry in _CONVENTIONS.items()
        if entry in names
    ]
    if len(runtimes) == 1:
        runtimes[0].is_default = True
    return runtimes
