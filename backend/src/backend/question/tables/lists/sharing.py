"""Share response normalization and one grant-summary row per resource."""

from typing import Any

from pydantic import field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import aliased
from sqlalchemy.sql import ColumnElement, Subquery
from sqlmodel import col

from backend.accounts.model import User
from backend.developer.model import DeveloperProfile
from backend.question.tables.projection import aggregate_values
from backend.question.tables.schemas import (
    QuestionTableRowBase,
    coerce_str_enum,
    normalize_list,
)
from backend.resources import AccessLevel, ResourceAccess


class SharedQuestionTableRowBase(QuestionTableRowBase):
    """Return question metadata with access levels from matching direct grants."""

    access_levels: list[AccessLevel | str]

    @field_validator("access_levels", mode="before")
    @classmethod
    def normalize_access_levels(cls, value: Any) -> list[Any] | None:
        """Parse grant arrays and normalize database enum names."""
        values = normalize_list(value)
        if values is None:
            return None
        return [coerce_str_enum(item, AccessLevel) for item in values]


def share_summary(matches: ColumnElement[bool], *, dialect: str) -> Subquery:
    """Aggregate matching direct grants into one metadata row per resource."""
    grantor_profile = aliased(DeveloperProfile)
    recipient_profile = aliased(DeveloperProfile)
    grantor = aliased(User)
    recipient = aliased(User)
    resource_id = col(ResourceAccess.resource_id)

    return (
        select(
            resource_id,
            aggregate_values(col(recipient.id), dialect).label("member_ids"),
            aggregate_values(col(recipient.email), dialect).label("granted_to_emails"),
            aggregate_values(col(ResourceAccess.access_level), dialect).label(
                "access_levels"
            ),
            func.min(col(ResourceAccess.created_at)).label("shared_at"),
            func.min(col(grantor.email)).label("granted_by_email"),
        )
        .select_from(ResourceAccess)
        .outerjoin(grantor_profile, grantor_profile.id == ResourceAccess.granted_by_id)
        .outerjoin(grantor, grantor.id == grantor_profile.user_id)
        .join(recipient_profile, recipient_profile.id == ResourceAccess.granted_to_id)
        .join(recipient, recipient.id == recipient_profile.user_id)
        .where(matches)
        .group_by(resource_id)
        .subquery("share_summary")
    )
