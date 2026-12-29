from pydantic import BaseModel
from sqlmodel import Session

from backend.repository import SQLModelRepository
from backend.runtime.models import QuestionInstance


class QuestionInstanceRepository(SQLModelRepository[QuestionInstance, BaseModel]):
    """Persist question instances within the caller's transaction."""

    def __init__(self, session: Session) -> None:
        """Bind persistence to the caller's session."""
        super().__init__(session, QuestionInstance)
