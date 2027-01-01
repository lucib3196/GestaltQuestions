from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, Enum as SAEnum, UniqueConstraint
from sqlmodel import Field, SQLModel

# =============================================================================
# Resource enums
# =============================================================================


class ResourceType(StrEnum):
    QUESTION = "question"
    COLLECTION = "collection"


class ResourceStatus(StrEnum):
    ARCHIVED = "archived"
    DRAFT = "draft"
    PUBLISHED = "published"


class AccessLevel(StrEnum):
    VIEW = "view"
    EDIT = "edit"
    FULL = "full"
    OWNER = "owner"


# =============================================================================
# Shared record fields
# =============================================================================


def utc_now() -> datetime:
    return datetime.now(UTC)


class ResourceRecordBase(SQLModel):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    updated_at: datetime = Field(
        default_factory=utc_now,
        sa_type=DateTime(timezone=True),  # type: ignore
        sa_column_kwargs={"onupdate": utc_now},
    )


# =============================================================================
# Resource table
# =============================================================================


class Resource(ResourceRecordBase, table=True):
    __tablename__ = "resource"  # type: ignore

    type: ResourceType = Field(sa_type=SAEnum(ResourceType, name="resource_type"))  # type: ignore
    status: ResourceStatus = Field(
        default=ResourceStatus.DRAFT,
        sa_type=SAEnum(ResourceStatus, name="resource_status"),  # type: ignore
    )
    owner_id: UUID | None = Field(default=None, foreign_key="developer_profile.id")


# =============================================================================
# Direct access grants
# =============================================================================


class ResourceAccess(ResourceRecordBase, table=True):
    __tablename__ = "resource_access"  # type: ignore
    __table_args__ = (
        UniqueConstraint(
            "resource_id",
            "granted_to_id",
            name="uq_resource_access_resource_developer",
        ),
        CheckConstraint(
            "access_level <> 'OWNER'", name="ck_resource_access_share_level"
        ),
    )

    resource_id: UUID = Field(foreign_key="resource.id", ondelete="CASCADE")
    granted_by_id: UUID | None = Field(default=None, foreign_key="developer_profile.id")
    granted_to_id: UUID = Field(foreign_key="developer_profile.id")
    access_level: AccessLevel = Field(
        sa_type=SAEnum(AccessLevel, name="resource_access_level")  # type: ignore
    )
