from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field
from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field as SQLField, SQLModel

from backend.question.models import QuestionRead
from backend.question_attempt.schema import QuizData
from backend.storage import FilePayload
from backend.utils import normalize_content

from .exceptions import MissingQuestionFileError

# =============================================================================
# Shared types and values
# =============================================================================

JSONType = JSON().with_variant(JSONB, "postgresql")


def utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(UTC)


class RuntimeLanguage(StrEnum):
    """Languages supported by question generators."""

    JAVASCRIPT = "javascript"
    PYTHON = "python"


class RuntimeConfigSource(StrEnum):
    """Identify where a runtime configuration originated."""

    MANUAL = "manual"
    CONFIG_FILE = "config_file"
    INFERRED = "inferred"


Language = RuntimeLanguage


# =============================================================================
# Common runtime configuration fields
# =============================================================================


class RunTimeConfigBase(SQLModel):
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


class QuestionRuntimeBase(RunTimeConfigBase):
    """Add availability and default-selection settings to an entry point."""

    is_default: bool = False
    enabled: bool = True


# =============================================================================
# Database models: runtime configurations and generated instances
# =============================================================================


class QuestionRunTime(QuestionRuntimeBase, table=True):
    """Store one runtime configuration per question and language."""

    __tablename__ = "question_runtime"  # type: ignore
    __table_args__ = (
        UniqueConstraint(
            "question_id",
            "language",
            name="uq_question_runtime_language",
        ),
        Index(
            "uq_question_runtime_default_enabled",
            "question_id",
            unique=True,
            postgresql_where=text("is_default=true AND enabled = true"),
            sqlite_where=text("is_default = 1 AND enabled = 1"),
        ),
    )

    id: UUID = SQLField(default_factory=uuid4, primary_key=True)
    question_id: UUID = SQLField(
        sa_column=Column(
            ForeignKey("question.id", ondelete="CASCADE"),
            nullable=False,
            primary_key=True,
        ),
    )
    source: RuntimeConfigSource = RuntimeConfigSource.INFERRED


class QuestionInstance(SQLModel, table=True):
    """Store one generated question variant and its source snapshots."""

    __tablename__ = "question_instance"  # type: ignore

    id: UUID = SQLField(default_factory=uuid4, primary_key=True)
    question_id: UUID = SQLField(
        foreign_key="question.id",
        ondelete="RESTRICT",
        index=True,
    )
    created_by_id: UUID | None = SQLField(
        default=None,
        foreign_key="user.id",
        ondelete="SET NULL",
        index=True,
    )
    created_at: datetime = SQLField(
        default_factory=utc_now,
        sa_type=DateTime(timezone=True),
    )

    question_snapshot: dict[str, Any] = SQLField(
        sa_column=Column(JSONType, nullable=False),
    )
    runtime_snapshot: dict[str, Any] | None = SQLField(
        default=None,
        sa_column=Column(JSONType, nullable=True),
    )

    question_html: str = SQLField(sa_type=Text)
    solution_html: str | None = SQLField(
        default=None,
        sa_type=Text,
    )
    quiz_data: dict[str, Any] = SQLField(
        default_factory=dict,
        sa_column=Column(JSONType, nullable=False),
    )
    logs: list[str] = SQLField(
        default_factory=list,
        sa_column=Column(JSONType, nullable=False),
    )


# =============================================================================
# Runtime configuration: creation, updates, and responses
# =============================================================================


class QuestionRuntimeCreate(QuestionRuntimeBase):
    """Describe a runtime configuration to create or synchronize."""

    source: RuntimeConfigSource = RuntimeConfigSource.MANUAL


class QuestionRuntimeUpdate(BaseModel):
    """Describe a partial update to an existing runtime configuration."""

    entry: str | None = None
    func_name: str | None = None
    is_default: bool | None = None
    enabled: bool | None = None


class QuestionRuntimeRead(QuestionRuntimeBase):
    """Expose a stored runtime configuration and its identity."""

    id: str | UUID
    question_id: str | UUID
    source: RuntimeConfigSource


# =============================================================================
# Uploaded package configuration and sandbox execution payloads
# =============================================================================


class RunTimeConfig(BaseModel):
    """Describe the array-based configuration consumed by the resolver."""

    runtimes: list[QuestionRuntimeBase]


class RuntimePackageConfig(BaseModel):
    """Describe the existing language-keyed package configuration."""

    default_language: RuntimeLanguage | None = None
    runtimes: dict[RuntimeLanguage, RunTimeConfigBase]


class RuntimeExecutionConfig(RunTimeConfigBase):
    """Combine a selected entry point with files sent to the sandbox."""

    files: dict[str, str] = Field(default_factory=dict)


# =============================================================================
# Saved question files and templates
# =============================================================================


class QuestionFiles(BaseModel):
    """Collect question templates and the normalized execution file map."""

    question_html: str
    solution_html: str | None = None
    files: dict[str, str]

    @classmethod
    def from_file_data(
        cls,
        question_files: list[FilePayload],
    ) -> QuestionFiles:
        """Build the question file map and require its question template."""
        files = {
            file.filename: normalize_content(file.content) for file in question_files
        }

        if "question.html" not in files:
            raise MissingQuestionFileError("Question must include question.html")

        return cls(
            question_html=files["question.html"],
            solution_html=files.get("solution.html"),
            files=files,
        )


# =============================================================================
# Prepared questions: static rendering or adaptive execution
# =============================================================================


class PreparedQuestionBase(BaseModel):
    """Carry the metadata and files needed for execution."""

    kind: Literal["static", "adaptive"]
    qmeta: QuestionRead
    question_files: QuestionFiles


class PreparedStaticQuestion(PreparedQuestionBase):
    """Represent a question ready for static rendering."""

    kind: Literal["static"] = "static"


class PreparedAdaptiveQuestion(PreparedQuestionBase):
    """Represent a question with a selected executable runtime."""

    kind: Literal["adaptive"] = "adaptive"
    runtime: RuntimeExecutionConfig


PreparedQuestion = Annotated[
    PreparedStaticQuestion | PreparedAdaptiveQuestion,
    Field(discriminator="kind"),
]


# =============================================================================
# Rendered question response
# =============================================================================


class RenderedQuestionBundle(BaseModel):
    """Return a generated question variant for browser rendering."""

    instance: UUID = Field(default_factory=uuid4)
    qmeta: QuestionRead
    question_html: str
    solution_html: str | None = None
    logs: list[str] = Field(default_factory=list)
    quiz_data: QuizData | dict[str, Any] | None = None

