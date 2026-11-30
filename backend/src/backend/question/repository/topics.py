from pydantic import BaseModel
from sqlalchemy import func
from sqlmodel import Session, col, select

from backend.question.models import Topic
from backend.repository import SQLModelRepository


class TopicRepository(SQLModelRepository[Topic, BaseModel]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, Topic)

    def get_by_name(self, name: str) -> Topic | None:
        statement = select(Topic).where(func.lower(col(Topic.name)) == name.lower())
        return self._session.exec(statement).one_or_none()

    def create_or_get(self, name: str) -> Topic:
        topic = self.get_by_name(name)
        if not topic:
            topic = self.add(Topic(name=name))
        return topic
