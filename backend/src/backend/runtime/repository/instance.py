from pydantic import BaseModel
from sqlmodel import Session

from backend.question_runtime.model import QuestionInstance
from backend.repository import SQLModelRepository


class QuestionInstanceRepository(SQLModelRepository[QuestionInstance, BaseModel]):
    """Persist question instances within the caller's transaction."""

    def __init__(self, session: Session) -> None:
        """Bind persistence to the caller's session."""
        super().__init__(session, QuestionInstance)
