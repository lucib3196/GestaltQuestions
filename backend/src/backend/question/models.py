from collections.abc import Sequence
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from pydantic import AliasChoices, BaseModel, ConfigDict, Field
from sqlalchemy import JSON, Column, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field as SQLField, Relationship, SQLModel

from backend.resources.models import Resource

# =============================================================================
# Enums and shared fields
# =============================================================================

JSONType = JSON().with_variant(JSONB, "postgresql")


class Status(StrEnum):
    ARCHIVED = "archived"
    DRAFT = "draft"
    PUBLISHED = "published"


class QType(StrEnum):
    MC = "mc"
    MCQ = "mcq"
    MA = "ma"
    TF = "tf"
    FB = "fb"
    NUM = "num"
    PARSONS = "parsons"
    MULTI = "multi"

    @property
    def display_name(self) -> str:
        return {
            QType.MC: "Multiple Choice",
            QType.MCQ: "Multiple Choice Question",
            QType.MA: "Multiple Answer",
            QType.TF: "True / False",
            QType.FB: "Fill in the Blank",
            QType.NUM: "Numerical",
            QType.PARSONS: "Parson",
            QType.MULTI: "Multiple Types",
        }[self]


class QuestionBase(SQLModel):
    """Fields shared by question records and API schemas."""

    title: str | None = SQLField(default=None, index=True)
    isAdaptive: bool = False
    ai_generated: bool = False


class QuestionLinkBase(SQLModel):
    """Question key shared by the taxonomy link tables."""

    question_id: UUID | None = SQLField(
        default=None,
        foreign_key="question.id",
        primary_key=True,
    )


# =============================================================================
# Database tables
# =============================================================================


class QuestionTopicLink(QuestionLinkBase, table=True):
    __tablename__ = "question_topic_link"  # type: ignore

    topic_id: UUID | None = SQLField(
        default=None,
        foreign_key="topic.id",
        primary_key=True,
    )


class QuestionQTypeLink(QuestionLinkBase, table=True):
    __tablename__ = "question_qtype_link"  # type: ignore

    qtype_id: UUID | None = SQLField(
        default=None,
        foreign_key="question_type.id",
        primary_key=True,
    )


# Categorizes questions by supported question type.
class QuestionType(SQLModel, table=True):
    __tablename__ = "question_type"  # type: ignore

    id: UUID = SQLField(default_factory=uuid4, primary_key=True)
    name: QType = SQLField(
        sa_column=Column(
            Enum(
                QType,
                name="qtype_enum",
                values_callable=lambda enum: [e.value for e in enum],
            ),
            index=True,
            unique=True,
            nullable=False,
        )
    )
    display_name: str | None = None
    description: str | None = None

    questions: list["Question"] = Relationship(
        back_populates="qType",
        link_model=QuestionQTypeLink,
    )


# Main question record and configuration.
class Question(QuestionBase, table=True):
    __tablename__ = "question"  # type: ignore

    id: UUID = SQLField(primary_key=True, foreign_key="resource.id")

    # Classification relationships.
    topics: list["Topic"] = Relationship(
        back_populates="questions",
        link_model=QuestionTopicLink,
    )
    qType: list["QuestionType"] = Relationship(
        back_populates="questions",
        link_model=QuestionQTypeLink,
    )
    # External storage location.
    storage_type: str = SQLField(default="cloud")
    storage_path: str | None = None


class QuestionBookmark(SQLModel, table=True):
    __tablename__ = "question_bookmark"  # type: ignore

    user_id: UUID = SQLField(
        sa_column=Column(
            ForeignKey("user.id", ondelete="CASCADE"),
            nullable=False,
            primary_key=True,
        ),
    )
    question_id: UUID = SQLField(
        sa_column=Column(
            ForeignKey("question.id", ondelete="CASCADE"),
            nullable=False,
            primary_key=True,
        ),
    )
    created_at: datetime = SQLField(default_factory=datetime.now)


class QuestionSourceReference(SQLModel, table=True):
    __tablename__ = "question_source_reference"  # type: ignore
    id: UUID = SQLField(default_factory=uuid4, primary_key=True)
    __table_args__ = (
        UniqueConstraint(
            "question_id",
            "source_question_id",
            name="uq_question_source_reference_source_question",
        ),
    )
    question_id: UUID = SQLField(
        sa_column=Column(
            ForeignKey("question.id", ondelete="CASCADE"),
            nullable=False,
            primary_key=True,
        ),
    )
    source_question_id: str = SQLField(index=True)  # info.json uuid

    raw_metadata: dict[str, Any] = SQLField(
        sa_column=Column(JSONType, nullable=False)
    )  # Stores the raw info.json
    imported_at: datetime = SQLField(default_factory=datetime.now)


# Topic taxonomy for grouping questions.
class Topic(SQLModel, table=True):
    __tablename__ = "topic"  # type: ignore

    id: UUID = SQLField(default_factory=uuid4, primary_key=True, index=True)
    name: str = SQLField(index=True, unique=True)
    description: str | None = SQLField(default=None)

    questions: list[Question] = Relationship(
        back_populates="topics",
        link_model=QuestionTopicLink,
    )


# =============================================================================
# API schemas
# =============================================================================


class QuestionRelationships(BaseModel):
    topics: Sequence[str] = Field(default_factory=list)
    qType: Sequence[str] = Field(default_factory=list)


class QuestionCreate(QuestionBase, QuestionRelationships):
    model_config = ConfigDict(extra="ignore", from_attributes=False)

    title: str = Field(...)
    status: Status | None = None


class QuestionInternalCreate(QuestionCreate):
    storage_path: str | None = None
    storage_type: str = "cloud"
    created_by_id: UUID | None = None


class QuestionUpdate(BaseModel):
    title: str | None = None
    ai_generated: bool | None = None
    isAdaptive: bool | None = None
    topics: Sequence[str] | None = None
    qType: Sequence[str] | None = None
    status: Status | None = None

    model_config = ConfigDict(extra="forbid")


class UpdateFile(BaseModel):
    question_id: str | UUID
    filename: str
    new_content: str | dict


class QuestionRead(QuestionBase, QuestionRelationships):
    model_config = ConfigDict(from_attributes=True)

    id: UUID | str = Field(validation_alias=AliasChoices("id", "uuid"))
    storage_path: str | None = None
    storage_type: str
    status: Status
    created_by_id: UUID | None = None
    isAdaptive: bool = Field(...)
    ai_generated: bool = Field(...)

    @classmethod
    def from_question(cls, resource: Resource, question: Question) -> "QuestionRead":
        """Build a question response from the resource and question rows."""
        return cls(
            **question.model_dump(),
            status=Status(resource.status.value),
            created_by_id=resource.owner_id,
            topics=[topic.name for topic in question.topics],
            qType=[question_type.name for question_type in question.qType],
        )


class QuestionTableRow(BaseModel):
    title: str
    question_id: UUID | str
    isAdaptive: bool
    ai_generated: bool
    status: Status
    user_id: str | UUID
    created_by: str | None = None
    institution: str


class QuestionFilter(BaseModel):
    title: str
    status: Status | None = None


class QuestionInfo(BaseModel):
    id: UUID | str = Field(validation_alias=AliasChoices("id", "uuid"))
    title: str
    topic: str | list[str] = Field(default_factory=list)
    isAdaptive: bool
    ai_generated: bool = False
    createdBy: str | None = None
    institution: str | None = None
    qType: QType | list[QType]
    codelang: str | list[str] = Field(default_factory=list)

    model_config = ConfigDict(extra="ignore")
