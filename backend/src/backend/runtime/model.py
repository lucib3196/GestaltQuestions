from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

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
from sqlmodel import Field, SQLModel

JSONType = JSON().with_variant(JSONB, "postgresql")


def utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(UTC)


class RuntimeLanguage(StrEnum):
    JAVASCRIPT = "javascript"
    PYTHON = "python"


class RuntimeConfigSource(StrEnum):
    MANUAL = "manual"
    CONFIG_FILE = "config_file"
    INFERRED = "inferred"


class QuestionRunTime(SQLModel, table=True):
    __tablename__ = "question_runtime"  # type: ignore
    __table_args__ = (
        UniqueConstraint(
            "question_id", "language", name="uq_question_runtime_language"
        ),
        # Constraint ensures that each question can have at most one runtime per language.
        # Example q123->javascript occurs only once q123->python is valid,
        Index(
            "uq_question_runtime_default_enabled",
            "question_id",
            unique=True,
            postgresql_where=text("is_default=true AND enabled = true"),
            sqlite_where=text("is_default = 1 AND enabled = 1"),
        ),
    )
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    question_id: UUID = Field(
        sa_column=Column(
            ForeignKey("question.id", ondelete="CASCADE"),
            nullable=False,
            primary_key=True,
        ),
    )

    language: RuntimeLanguage = Field(index=True)
    entry: str
    func_name: str = "generate"

    source: RuntimeConfigSource = RuntimeConfigSource.INFERRED

    is_default: bool = False
    enabled: bool = True


class QuestionInstance(SQLModel, table=True):
    """Store the content and generated data for one question instance."""

    __tablename__ = "question_instance" # type: ignore

    id: UUID = Field(default_factory=uuid4, primary_key=True)

    question_id: UUID = Field(
        foreign_key="question.id",
        ondelete="RESTRICT",
        index=True,
    )

    created_by_id: UUID | None = Field(
        default=None,
        foreign_key="user.id",
        ondelete="SET NULL",
        index=True,
    )

    created_at: datetime = Field(
        default_factory=utc_now,
        sa_type=DateTime(timezone=True),
    )

    # Display metadata as it existed when this instance was generated.
    question_snapshot: dict[str, Any] = Field(
        sa_column=Column(JSONType, nullable=False),
    )

    # Selected runtime configuration; None for static questions.
    runtime_snapshot: dict[str, Any] | None = Field(
        default=None,
        sa_column=Column(JSONType, nullable=True),
    )

    question_html: str = Field(sa_type=Text)

    solution_html: str | None = Field(
        default=None,
        sa_type=Text,
    )

    # Complete generator output: params, correct_answers, rounding, etc.
    quiz_data: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSONType, nullable=False),
    )

    logs: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSONType, nullable=False),
    )


class RenderedQuestionBundle(BaseModel):
    instance: UUID = Field(default_factory=uuid4)
    qmeta: QuestionRead
    question_html: str
    solution_html: str | None = None
    logs: list[str] = []
    quiz_data: QuizData | dict | None = None
