"""Exercise filename conventions through the public runtime interface."""

import pytest

from backend.runtime import (
    InvalidFilePayloadError,
    RuntimeConfigSource,
    RuntimeLanguage,
    discover_runtimes,
)


@pytest.mark.parametrize(
    ("entry", "language"),
    [("server.py", RuntimeLanguage.PYTHON), ("server.js", RuntimeLanguage.JAVASCRIPT)],
)
def test_single_generator_becomes_default(
    entry: str, language: RuntimeLanguage
) -> None:
    """Only a conventional entry can establish the inferred default."""
    (runtime,) = discover_runtimes(["config.json", "server2.py", entry])
    assert runtime.language == language
    assert runtime.entry == entry
    assert runtime.func_name == "generate"
    assert runtime.source == RuntimeConfigSource.INFERRED
    assert runtime.enabled is True
    assert runtime.is_default is True


def test_multiple_generators_have_no_inferred_default() -> None:
    """Leave selection to the caller when both languages are available."""
    discovered = discover_runtimes(["server.py", "server.js"])
    assert {runtime.language for runtime in discovered} == {
        RuntimeLanguage.PYTHON,
        RuntimeLanguage.JAVASCRIPT,
    }
    assert all(not runtime.is_default for runtime in discovered)


def test_no_conventional_generator() -> None:
    """Ignore templates, configuration files and nonstandard generator names."""
    assert (
        discover_runtimes(["question.html", "helper.py", "server2.py", "config.json"])
        == []
    )


def test_discover_rejects_duplicate_filenames() -> None:
    """Reject duplicate names before resolving conventions."""
    with pytest.raises(InvalidFilePayloadError, match="duplicate filenames"):
        discover_runtimes(["server.py", "server.py"])
