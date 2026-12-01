from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import JSON, Column, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field as SQLField, Relationship, SQLModel

# =============================================================================
# Enums and shared fields
# =============================================================================

JSONType = JSON().with_variant(JSONB, "postgresql")


class Status(StrEnum):
    ARCHIVED = "archived"
    DRAFT = "draft"
    PUBLISHED = "published"


class QuestionCollectionBase(SQLModel):
    """Fields shared by collection records and API schemas."""

    title: str = SQLField(index=True)
    description: str | None = None


# =============================================================================
# Database tables
# =============================================================================


class QuestionCollection(QuestionCollectionBase, table=True):
    __tablename__ = "question_collection"  # type: ignore

    id: UUID = SQLField(primary_key=True, foreign_key="resource.id")
    customization: dict[str, Any] | None = SQLField(
        sa_column=Column(JSONType, nullable=False), default_factory=dict
    )

    # Nested information
    parent_id: UUID | None = SQLField(
        default=None,
        foreign_key="question_collection.id",
        index=True,
    )
    parent: Optional["QuestionCollection"] = Relationship(
        back_populates="children",
        sa_relationship_kwargs={"remote_side": "QuestionCollection.id"},
    )
    children: list["QuestionCollection"] = Relationship(
        back_populates="parent",
        sa_relationship_kwargs={"cascade": "all, delete"},
    )


class QuestionCollectionLink(SQLModel, table=True):
    __tablename__ = "question_collection_link"  # type: ignore

    question_id: UUID | None = SQLField(
        sa_column=Column(
            ForeignKey("question.id", ondelete="CASCADE"),
            nullable=False,
            primary_key=True,
        ),
    )
    collection_id: UUID = SQLField(
        sa_column=Column(
            ForeignKey("question_collection.id", ondelete="CASCADE"),
            nullable=False,
            primary_key=True,
        ),
    )


class QuestionCollectionBookmark(SQLModel, table=True):
    __tablename__ = "question_collection_bookmark"  # type: ignore

    user_id: UUID = SQLField(
        sa_column=Column(
            ForeignKey("user.id", ondelete="CASCADE"),
            nullable=False,
            primary_key=True,
        ),
    )
    collection_id: UUID = SQLField(
        sa_column=Column(
            ForeignKey("question_collection.id", ondelete="CASCADE"),
            nullable=False,
            primary_key=True,
        ),
    )
    created_at: datetime = SQLField(default_factory=lambda: datetime.now(UTC))


# =============================================================================
# API schemas
# =============================================================================


class CollectionCustomization(BaseModel):
    model_config = ConfigDict(extra="forbid")

    color: str | None = None
    icon: str | None = None
    schema_version: Literal[1] = 1


class QuestionCollectionCreate(QuestionCollectionBase):
    model_config = ConfigDict(from_attributes=False)

    customization: CollectionCustomization = Field(
        default_factory=CollectionCustomization
    )
    parent_id: str | UUID | None = None


class QuestionCollectionUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: Status | None = None
    customization: CollectionCustomization | None = None
    parent_id: UUID | str | None = None


class QuestionCollectionMembership(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str


class QuestionCollectionRead(QuestionCollectionBase):
    model_config = ConfigDict(from_attributes=False)

    id: UUID | None
    owner_id: UUID | None
    status: Status | None
    description: str | None = Field(...)
    customization: CollectionCustomization | None
    parent_id: UUID | None
    created_at: datetime
    updated_at: datetime
    question_ids: list[UUID] = Field(default_factory=list)
    subcollections_len: int

    @classmethod
    def from_collection(
        cls,
        collection: QuestionCollection,
        question_ids: list[UUID] | None = None,
    ) -> "QuestionCollectionRead":
        return cls(
            id=collection.id,
            owner_id=collection.owner_id,
            title=collection.title,
            status=collection.status,
            description=collection.description,
            customization=(
                CollectionCustomization.model_validate(collection.customization)
                if collection.customization
                else None
            ),
            parent_id=collection.parent_id,
            created_at=collection.created_at,
            updated_at=collection.updated_at,
            question_ids=question_ids or [],
            subcollections_len=len(collection.children),
        )
