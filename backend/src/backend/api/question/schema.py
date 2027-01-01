from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from backend.resources import AccessLevel


class WriteFilePayload(BaseModel):
    """Content to write to a question file."""

    content: str


class QuestionSharePreviewRequest(BaseModel):
    """Preview an existing grant change, using explicit null for removal."""

    model_config = ConfigDict(extra="forbid")

    target_user_id: UUID
    proposed_direct: (
        Literal[AccessLevel.VIEW, AccessLevel.EDIT, AccessLevel.FULL] | None
    )
