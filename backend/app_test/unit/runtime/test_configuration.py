"""Check the public configuration contracts used by callers."""

import pytest
from pydantic import ValidationError

from backend.runtime import (
    RuntimeConfig,
    RuntimeConfigCreate,
    RuntimeConfigSource,
    RuntimeEntryPoint,
    RuntimeLanguage,
)


def test_entry_point_and_configuration_defaults() -> None:
    """A preview identifies code, while saved settings also control availability."""
    entry = RuntimeEntryPoint(language=RuntimeLanguage.PYTHON, entry="custom.py")
    assert entry.model_dump(mode="json") == {
        "language": "python",
        "entry": "custom.py",
        "func_name": "generate",
    }
    config = RuntimeConfigCreate(**entry.model_dump())
    assert config.enabled
    assert not config.is_default
    assert config.source == RuntimeConfigSource.MANUAL


def test_configuration_requires_entry() -> None:
    """A language alone is a selection, not a complete configuration."""
    with pytest.raises(ValidationError, match="entry"):
        RuntimeConfig.model_validate({"language": "python"})
