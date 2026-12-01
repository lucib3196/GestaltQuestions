from pydantic import BaseModel


class WriteFilePayload(BaseModel):
    """Content to write to a question file."""

    content: str
