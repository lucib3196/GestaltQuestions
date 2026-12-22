import json

import pytest

from backend.runtime.exceptions import (
    ConfigurationError,
    InvalidEntryError,
    InvalidFilePayloadError,
    RuntimeResolutionError,
)
from backend.runtime.model import RuntimeConfigSource, RuntimeLanguage
from backend.runtime.service.resolver import RuntimeResolver
from backend.storage import FilePayload


@pytest.fixture
def resolver() -> RuntimeResolver:
    """Provide a resolver without storage or repository dependencies."""
    return RuntimeResolver()


def _files_with_config(
    runtimes: list[dict[str, object]],
    *entries: str,
) -> list[FilePayload]:
    """Build a package containing configuration and named entry files."""
    return [
        FilePayload(
            filename="config.json",
            content=json.dumps({"runtimes": runtimes}),
        ),
        *[FilePayload(filename=entry, content="") for entry in entries],
    ]


# Configuration-derived runtimes


def test_resolve_uses_configured_entry_and_function(
    resolver: RuntimeResolver,
) -> None:
    """Use explicit configuration when conventional files are also present."""
    files = _files_with_config(
        [
            {
                "language": "python",
                "entry": "generators/problem.py",
                "func_name": "build_question",
            },
        ],
        "generators/problem.py",
        "server.py",
        "server.js",
    )

    discovered = resolver.discover(files)
    runtime = resolver.resolve(files)

    assert len(discovered) == 1
    assert runtime.language == RuntimeLanguage.PYTHON
    assert runtime.entry == "generators/problem.py"
    assert runtime.func_name == "build_question"
    assert runtime.source == RuntimeConfigSource.CONFIG_FILE
    assert runtime.is_default is True


@pytest.mark.parametrize(
    ("requested_language", "expected_entry"),
    [
        (None, "server.py"),
        (RuntimeLanguage.JAVASCRIPT, "server.js"),
    ],
    ids=["configured-default", "explicit-language-overrides-default"],
)
def test_resolve_selects_configured_runtime(
    resolver: RuntimeResolver,
    requested_language: RuntimeLanguage | None,
    expected_entry: str,
) -> None:
    """Honor the configured default or an explicitly requested language."""
    files = _files_with_config(
        [
            {
                "language": "python",
                "entry": "server.py",
                "is_default": True,
            },
            {
                "language": "javascript",
                "entry": "server.js",
            },
        ],
        "server.py",
        "server.js",
    )

    runtime = resolver.resolve(files, language=requested_language)

    assert runtime.entry == expected_entry
    assert runtime.source == RuntimeConfigSource.CONFIG_FILE


def test_resolve_excludes_disabled_runtimes(
    resolver: RuntimeResolver,
) -> None:
    """Select the sole enabled runtime and reject a disabled language."""
    files = _files_with_config(
        [
            {
                "language": "python",
                "entry": "server.py",
                "enabled": False,
                "is_default": True,
            },
            {
                "language": "javascript",
                "entry": "server.js",
            },
        ],
        "server.py",
        "server.js",
    )

    runtime = resolver.resolve(files)

    assert runtime.language == RuntimeLanguage.JAVASCRIPT
    assert runtime.is_default is True

    with pytest.raises(RuntimeResolutionError, match="No enabled runtime"):
        resolver.resolve(files, language=RuntimeLanguage.PYTHON)


# Runtimes inferred from files


@pytest.mark.parametrize(
    ("entry", "expected_language"),
    [
        ("server.py", RuntimeLanguage.PYTHON),
        ("server.js", RuntimeLanguage.JAVASCRIPT),
    ],
)
def test_resolve_infers_a_single_runtime(
    resolver: RuntimeResolver,
    entry: str,
    expected_language: RuntimeLanguage,
) -> None:
    """Infer a conventional entry and select it automatically."""
    files = [FilePayload(filename=entry, content="")]

    runtime = resolver.resolve(files)

    assert runtime.language == expected_language
    assert runtime.entry == entry
    assert runtime.func_name == "generate"
    assert runtime.source == RuntimeConfigSource.INFERRED
    assert runtime.enabled is True
    assert runtime.is_default is True


def test_resolve_requires_selection_for_multiple_inferred_runtimes(
    resolver: RuntimeResolver,
) -> None:
    """Keep discovery available while reporting ambiguous selection."""
    files = [
        FilePayload(filename="server.py", content=""),
        FilePayload(filename="server.js", content=""),
    ]

    discovered = resolver.discover(files)

    assert {runtime.language for runtime in discovered} == {
        RuntimeLanguage.PYTHON,
        RuntimeLanguage.JAVASCRIPT,
    }
    assert all(not runtime.is_default for runtime in discovered)

    with pytest.raises(RuntimeResolutionError, match="Multiple runtimes"):
        resolver.resolve(files)

    selected = resolver.resolve(
        files,
        language=RuntimeLanguage.JAVASCRIPT,
    )

    assert selected.entry == "server.js"


def test_resolve_reports_when_no_generator_is_found(
    resolver: RuntimeResolver,
) -> None:
    """Treat templates and helper files as insufficient for execution."""
    files = [
        FilePayload(filename="question.html", content="<p>Question</p>"),
        FilePayload(filename="helper.py", content="VALUE = 42"),
    ]

    assert resolver.discover(files) == []

    with pytest.raises(RuntimeResolutionError, match="no enabled runtime"):
        resolver.resolve(files)


# Invalid inputs and configuration


@pytest.mark.parametrize(
    "content",
    [
        "{invalid json",
        "{}",
        '{"runtimes": {}}',
        '{"runtimes": [{"language": "ruby", "entry": "server.rb"}]}',
    ],
    ids=[
        "malformed-json",
        "missing-runtimes",
        "incorrect-runtimes-shape",
        "unsupported-language",
    ],
)
def test_discover_rejects_invalid_config_without_falling_back(
    resolver: RuntimeResolver,
    content: str,
) -> None:
    """Surface configuration errors even when a conventional entry exists."""
    files = [
        FilePayload(filename="config.json", content=content),
        FilePayload(filename="server.py", content=""),
    ]

    with pytest.raises(ConfigurationError, match="Invalid runtime configuration"):
        resolver.discover(files)


def test_discover_rejects_duplicate_filenames(
    resolver: RuntimeResolver,
) -> None:
    """Reject duplicate entries instead of silently overwriting one."""
    files = [
        FilePayload(filename="server.py", content="first"),
        FilePayload(filename="server.py", content="second"),
    ]

    with pytest.raises(InvalidFilePayloadError, match="duplicate filenames"):
        resolver.discover(files)


@pytest.mark.parametrize(
    ("runtimes", "error_type", "message"),
    [
        (
            [
                {"language": "python", "entry": "server.py"},
                {"language": "python", "entry": "another.py"},
            ],
            ConfigurationError,
            "at most one runtime per language",
        ),
        (
            [
                {
                    "language": "python",
                    "entry": "server.py",
                    "is_default": True,
                },
                {
                    "language": "javascript",
                    "entry": "server.js",
                    "is_default": True,
                },
            ],
            ConfigurationError,
            "at most one enabled default",
        ),
        (
            [{"language": "python", "entry": "missing.py"}],
            InvalidEntryError,
            "missing.py",
        ),
        (
            [
                {
                    "language": "python",
                    "entry": "server.py",
                    "func_name": " ",
                },
            ],
            ConfigurationError,
            "function name",
        ),
    ],
    ids=[
        "duplicate-language",
        "multiple-defaults",
        "missing-entry",
        "blank-function",
    ],
)
def test_discover_rejects_invalid_runtime_definitions(
    resolver: RuntimeResolver,
    runtimes: list[dict[str, object]],
    error_type: type[Exception],
    message: str,
) -> None:
    """Validate discovered definitions before returning them."""
    files = _files_with_config(runtimes, "server.py", "server.js")

    with pytest.raises(error_type, match=message):
        resolver.discover(files)
