"""Exercise generator discovery and validation through the public runtime interface."""

import pytest

from backend.runtime import (
    ConfigurationError,
    InvalidEntryError,
    InvalidFilePayloadError,
    RuntimeConfig,
    RuntimeConfigSource,
    RuntimeEntryPoint,
    RuntimeLanguage,
    RuntimeResolver,
)


@pytest.mark.parametrize(
    ("entry", "language"),
    [("server.py", RuntimeLanguage.PYTHON), ("server.js", RuntimeLanguage.JAVASCRIPT)],
)
def test_single_generator_becomes_default(
    entry: str, language: RuntimeLanguage
) -> None:
    """Only a conventional entry can establish the inferred default."""
    (runtime,) = RuntimeResolver.discover_runtimes(["config.json", "server2.py", entry])
    assert runtime.language == language
    assert runtime.entry == entry
    assert runtime.func_name == "generate"
    assert runtime.source == RuntimeConfigSource.INFERRED
    assert runtime.enabled is True
    assert runtime.is_default is True


def test_multiple_generators_have_no_inferred_default() -> None:
    """Leave selection to the caller when both languages are available."""
    discovered = RuntimeResolver.discover_runtimes(["server.py", "server.js"])
    assert {runtime.language for runtime in discovered} == {
        RuntimeLanguage.PYTHON,
        RuntimeLanguage.JAVASCRIPT,
    }
    assert all(not runtime.is_default for runtime in discovered)


def test_no_conventional_generator() -> None:
    """Ignore templates, configuration files and nonstandard generator names."""
    assert (
        RuntimeResolver.discover_runtimes(
            ["question.html", "helper.py", "server2.py", "config.json"]
        )
        == []
    )


def test_discover_rejects_duplicate_filenames() -> None:
    """Reject duplicate names before resolving conventions."""
    with pytest.raises(InvalidFilePayloadError, match="duplicate filenames"):
        RuntimeResolver.discover_runtimes(["server.py", "server.py"])


@pytest.mark.parametrize(
    ("language", "entry"),
    [
        (RuntimeLanguage.PYTHON, "server.py"),
        (RuntimeLanguage.PYTHON, "server2.py"),
        (RuntimeLanguage.PYTHON, "custom.generator.py"),
        (RuntimeLanguage.JAVASCRIPT, "server.js"),
        (RuntimeLanguage.JAVASCRIPT, "alternative.js"),
    ],
)
def test_valid_entry_extensions(language: RuntimeLanguage, entry: str) -> None:
    """Allow custom filenames with the conventional suffix."""
    runtime = RuntimeEntryPoint(language=language, entry=entry)
    RuntimeResolver.validate_entry_point(runtime, [entry])


@pytest.mark.parametrize(
    ("language", "entry"),
    [
        (RuntimeLanguage.PYTHON, "server.js"),
        (RuntimeLanguage.JAVASCRIPT, "server.py"),
        (RuntimeLanguage.PYTHON, "question.html"),
        (RuntimeLanguage.PYTHON, "generator"),
        (RuntimeLanguage.PYTHON, "generator.py.txt"),
    ],
)
def test_invalid_entry_extensions(language: RuntimeLanguage, entry: str) -> None:
    """Check the final suffix even when the file exists."""
    runtime = RuntimeEntryPoint(language=language, entry=entry)
    with pytest.raises(InvalidEntryError, match="extension"):
        RuntimeResolver.validate_entry_point(runtime, [entry])


def test_missing_entry() -> None:
    """Reject an absent generator even when the suffix matches."""
    runtime = RuntimeEntryPoint(language=RuntimeLanguage.PYTHON, entry="missing.py")
    with pytest.raises(InvalidEntryError, match=r"missing\.py"):
        RuntimeResolver.validate_entry_point(runtime, [])


def test_blank_function_name() -> None:
    """Reject a blank generator function."""
    runtime = RuntimeEntryPoint(
        language=RuntimeLanguage.PYTHON, entry="server.py", func_name=" "
    )
    with pytest.raises(ConfigurationError, match="function name"):
        RuntimeResolver.validate_entry_point(runtime, ["server.py"])


def test_disabled_entries_are_skipped_but_languages_must_remain_unique() -> None:
    """A disabled generator can be missing but still occupies its language."""
    disabled = RuntimeConfig(
        language=RuntimeLanguage.PYTHON, entry="absent.py", enabled=False
    )
    RuntimeResolver.validate_configurations([disabled], [])
    with pytest.raises(ConfigurationError, match="one runtime per language"):
        RuntimeResolver.validate_configurations([disabled, disabled], [])


def test_only_enabled_defaults_count() -> None:
    """Only one enabled generator may be the default."""
    python = RuntimeConfig(
        language=RuntimeLanguage.PYTHON, entry="server.py", is_default=True
    )
    javascript = RuntimeConfig(
        language=RuntimeLanguage.JAVASCRIPT, entry="server.js", is_default=True
    )
    names = ["server.py", "server.js"]
    with pytest.raises(ConfigurationError, match="one enabled default"):
        RuntimeResolver.validate_configurations([python, javascript], names)
    javascript.enabled = False
    RuntimeResolver.validate_configurations([python, javascript], names)
