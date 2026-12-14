from collections.abc import Sequence
from pathlib import Path, PurePosixPath
from uuid import UUID

from sqlmodel import Session

from backend.developer.model import DeveloperProfile
from backend.question.exceptions import QuestionNotFound, QuestionValidationError
from backend.question.models import (
    Question,
    QuestionCreate,
    QuestionInfo,
    QuestionRead,
    QuestionRelationships,
    QuestionType,
    QuestionUpdate,
    Topic,
)
from backend.question.repository.qtype import QuestionTypeRepository
from backend.question.repository.topics import TopicRepository
from backend.repository import SQLModelRepository
from backend.resources.models import Resource


class QuestionRepository(SQLModelRepository[Question, QuestionUpdate]):
    def __init__(self, session: Session) -> None:
        self._topics = TopicRepository(session)
        self._qtypes = QuestionTypeRepository(session)
        super().__init__(session, Question)

    def create_record(self, data: QuestionCreate, *, resource_id: UUID) -> Question:
        """Build a question using the resource ID supplied by the manager."""
        topics, question_types = self._resolve_relationships(data)
        question = Question(
            id=resource_id,
            title=data.title,
            ai_generated=data.ai_generated,
            isAdaptive=data.isAdaptive,
        )
        return self.set_relationships(
            question, topics=topics, question_types=question_types
        )

    def edit(self, record: Question, update: QuestionUpdate | None = None) -> Question:
        if update is None:
            return super().edit(record)

        topics, question_types = self._resolve_relationships(update)
        scalar_update = QuestionUpdate.model_validate(
            update.model_dump(
                exclude={"topics", "qType", "status"},
                exclude_unset=True,
                exclude_none=True,
            )
        )
        record = super().edit(record, scalar_update)
        return self.set_relationships(
            record, topics=topics, question_types=question_types
        )

    def get_relationships(self, question_id: UUID) -> QuestionRelationships:
        question = self._require_question(question_id)
        return QuestionRelationships(
            topics=[topic.name for topic in question.topics],
            qType=[question_type.name for question_type in question.qType],
        )

    def set_relationships(
        self,
        question: Question,
        *,
        topics: Sequence[Topic] | None = None,
        question_types: Sequence[QuestionType] | None = None,
    ) -> Question:
        if topics is not None:
            question.topics = list(topics)

        if question_types is not None:
            question.qType = list(question_types)
        return question

    def to_read(self, question_id: UUID) -> QuestionRead:
        return QuestionRead.from_question(self._require_question(question_id))

    def to_info(
        self,
        question_id: UUID,
        *,
        codelang: Sequence[str] = (),
    ) -> QuestionInfo:
        question = self._require_question(question_id)
        relationships = self.get_relationships(question_id)
        resource = self._session.get(Resource, question_id)
        developer = (
            self._session.get(DeveloperProfile, resource.owner_id)
            if resource is not None and resource.owner_id is not None
            else None
        )
        user = developer.user if developer is not None else None
        institution = user.institution if user is not None else None

        return QuestionInfo(
            **question.model_dump(),
            topic=list(relationships.topics),
            qType=list(relationships.qType),  # type: ignore
            createdBy=user.email if user is not None else "",
            institution=institution.name if institution is not None else "",
            codelang=list(codelang),
        )

    def set_path(self, question_id: UUID, path: Path | str) -> Question:
        question = self._require_question(question_id)
        question.storage_path = PurePosixPath(path).as_posix().rstrip("/") + "/"
        return self.edit(question)

    def _resolve_relationships(
        self, data: QuestionCreate | QuestionUpdate
    ) -> tuple[list[Topic] | None, list[QuestionType] | None]:
        question_types = None
        if data.qType is not None:
            question_types = []
            for name in dict.fromkeys(name.lower() for name in data.qType):
                try:
                    question_type = self._qtypes.get_by_name(name)
                except ValueError as error:
                    raise QuestionValidationError(
                        f"Unknown question type: {name}"
                    ) from error
                if question_type is None:
                    raise QuestionValidationError(f"Unknown question type: {name}")
                question_types.append(question_type)

        topics = None
        if data.topics is not None:
            topics_by_name: dict[str, Topic] = {}
            for name in data.topics:
                key = name.lower()
                if key not in topics_by_name:
                    topics_by_name[key] = self._topics.create_or_get(name)
            topics = list(topics_by_name.values())

        return topics, question_types

    def _require_question(self, question_id: UUID) -> Question:
        question = self.get(question_id)
        if question is None:
            raise QuestionNotFound(question_id)
        return question
