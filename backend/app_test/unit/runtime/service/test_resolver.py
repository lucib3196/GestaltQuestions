import pytest

from backend.runtime.exceptions import InvalidFilePayloadError, RuntimeResolutionError
from backend.runtime.model import RuntimeConfigSource, RuntimeLanguage
from backend.runtime.service.resolver import RuntimeResolver


@pytest.fixture
def resolver() -> RuntimeResolver:
    """Provide a resolver without storage or repository dependencies."""
    return RuntimeResolver()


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
    files = [entry]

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
    files = ["server.py", "server.js"]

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
    files = ["question.html", "helper.py", "server2.py", "config.json"]

    assert resolver.discover(files) == []

    with pytest.raises(RuntimeResolutionError, match="No conventional runtime"):
        resolver.resolve(files)


def test_discover_ignores_config_and_custom_entries(resolver: RuntimeResolver) -> None:
    """Only the conventional generator becomes an inferred runtime."""
    runtime = resolver.resolve(["config.json", "server2.py", "server.py"])
    assert runtime.entry == "server.py"
    assert runtime.source == RuntimeConfigSource.INFERRED


def test_resolve_rejects_unavailable_language(resolver: RuntimeResolver) -> None:
    """An explicit language cannot fall back to a different generator."""
    with pytest.raises(RuntimeResolutionError, match="javascript"):
        resolver.resolve(["server.py"], language=RuntimeLanguage.JAVASCRIPT)


def test_discover_rejects_duplicate_filenames(resolver: RuntimeResolver) -> None:
    """Reject duplicate names before resolving conventions."""
    with pytest.raises(InvalidFilePayloadError, match="duplicate filenames"):
        resolver.discover(["server.py", "server.py"])
