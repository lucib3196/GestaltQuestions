"""Persisted question runtime configurations and generated instances."""

from __future__ import annotations

from datetime import UTC, datetime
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
from sqlmodel import Field as SQLField, SQLModel

from .configuration import RuntimeConfig, RuntimeConfigSource

JSONType = JSON().with_variant(JSONB, "postgresql")


def utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(UTC)


class QuestionRuntime(RuntimeConfig, table=True):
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
        sa_type=DateTime(timezone=True),  # type: ignore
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
