"""Define request payloads for collection endpoints."""

from uuid import UUID

from pydantic import BaseModel


class CollectionQuestionPayload(BaseModel):
    """Identify the question to add to a collection."""

    question_id: UUID
