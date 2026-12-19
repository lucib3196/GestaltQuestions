"""Common question-list search fields, response fields, and normalization."""

import json
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, ValidationInfo, field_validator

from backend.question import QType
from backend.resources import ResourceStatus
from backend.runtime.model import RuntimeLanguage

EnumMap = dict[str, type[StrEnum]]


class QuestionSearchParamsBase(BaseModel):
    """Filters and pagination common to all question lists."""

    question_id: UUID | None = Field(
        default=None, description="Filter questions based on question id"
    )
    question_ids: list[UUID] | None = Field(
        default=None, description="Filter questions based on question ids"
    )
    search: str | None = Field(default=None, description="Search query for title")
    status: ResourceStatus | None = Field(
        default=None, description="Filter questions based on status"
    )
    topic: str | None = Field(
        default=None, description="General term for searching topics"
    )
    qtype: QType | list[QType] | None = Field(
        default=None, description="Filter based on question type"
    )
    language: RuntimeLanguage | list[RuntimeLanguage] | None = Field(
        default=None,
        description="Search questions based on runtime language",
    )
    isAdaptive: bool | None = Field(
        default=None, description="Filter questions based on adaptive status"
    )
    ai_generated: bool | None = Field(
        default=None, description="Filter questions based on AI generation status"
    )

    limit: int = Field(
        default=1000, description="Maximum number of questions to return"
    )
    offset: int = Field(default=0, description="Number of questions to skip")


ENUM_FIELDS: EnumMap = {
    "available_runtimes": RuntimeLanguage,
    "question_type": QType,
}


class QuestionTableRowBase(BaseModel):
    """Metadata returned by every question grid."""

    question_id: UUID
    title: str | None
    isAdaptive: bool
    ai_generated: bool | None = None
    status: ResourceStatus | str
    topics: list[str | None] | None
    question_type: list[QType | None] | None
    available_runtimes: list[RuntimeLanguage | None] | None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("topics", "question_type", "available_runtimes", mode="before")
    @classmethod
    def normalize_array_fields(
        cls, value: Any, info: ValidationInfo
    ) -> list[Any] | None:
        """Parse SQLite lists and normalize database enum names."""
        values = normalize_list(value)

        enum_type = ENUM_FIELDS.get(info.field_name or "", None)
        if enum_type is None or values is None:
            return values

        return [coerce_str_enum(item, enum_type) for item in values]


def normalize_list(value: Any) -> list[Any] | None:
    """Return list data from PostgreSQL arrays or SQLite JSON strings."""
    if value is None:
        return None

    if isinstance(value, list):
        return value

    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return [value]

        if isinstance(parsed, list):
            return parsed

        return [parsed]

    return [value]


def coerce_str_enum[EnumT: StrEnum](value: Any, enum_type: type[EnumT]) -> EnumT | Any:
    """Resolve both enum values and the names used in database aggregates."""
    if isinstance(value, enum_type):
        return value

    if isinstance(value, str):
        try:
            return enum_type(value)
        except ValueError:
            pass

        try:
            return enum_type[value]
        except KeyError:
            pass

    return value
