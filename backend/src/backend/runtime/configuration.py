"""Generator entry points, saved settings and per-request selection."""

from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel
from sqlmodel import Field as SQLField, SQLModel


class RuntimeLanguage(StrEnum):
    """Languages supported by question generators."""

    JAVASCRIPT = "javascript"
    PYTHON = "python"


DEFAULT_RUNTIME_LANGUAGE = RuntimeLanguage.JAVASCRIPT


class RuntimeConfigSource(StrEnum):
    """Identify where a runtime configuration originated."""

    MANUAL = "manual"
    CONFIG_FILE = "config_file"  # Legacy database records
    INFERRED = "inferred"


class RuntimeEntryPoint(SQLModel):
    """Describe the entry point used to execute a question generator."""

    language: RuntimeLanguage = SQLField(
        index=True,
        description="Language used to execute the generator.",
    )
    entry: str = SQLField(
        description="Generator entry file, such as server.py or server.js.",
    )
    func_name: str = SQLField(
        default="generate",
        description="Function invoked by the runtime.",
    )


class RuntimeConfig(RuntimeEntryPoint):
    """Add availability and default-selection settings to an entry point."""

    is_default: bool = False
    enabled: bool = True


class RuntimeConfigCreate(RuntimeConfig):
    """Describe a runtime configuration to create or synchronize."""

    source: RuntimeConfigSource = RuntimeConfigSource.MANUAL


class RuntimeSettings(BaseModel):
    """Define settings for a runtime identified by its language."""

    entry: str
    func_name: str = "generate"
    enabled: bool = True
    is_default: bool = False


class RuntimeConfigUpdate(BaseModel):
    """Describe a partial update to an existing runtime configuration."""

    entry: str | None = None
    func_name: str | None = None
    is_default: bool | None = None
    enabled: bool | None = None


class RuntimeConfigRead(RuntimeConfig):
    """Expose a stored runtime configuration and its identity."""

    id: str | UUID
    question_id: str | UUID
    source: RuntimeConfigSource


# None selects the stored default. An entry point bypasses runtime lookup.
RuntimeSelection = RuntimeLanguage | RuntimeEntryPoint | None
