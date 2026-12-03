from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select

from backend.core import logger
from backend.question_runtime.exceptions import QuestionRuntimeReadError
from backend.question_runtime.model import QuestionRunTime, RuntimeLanguage
from backend.question_runtime.schema import QuestionRuntimeUpdate
from backend.repository import SQLModelRepository


class QuestionRuntimeRepository(
    SQLModelRepository[QuestionRunTime, QuestionRuntimeUpdate]
):
    """Persist runtime configurations within the caller's transaction."""

    def __init__(self, session: Session) -> None:
        """Bind persistence to the caller's session."""
        super().__init__(session, QuestionRunTime)

    async def list_question_runtimes(
        self, question_id: UUID, *, include_disabled: bool = False
    ) -> Sequence[QuestionRunTime]:
        """Return a question's runtimes, limited to enabled ones by default."""
        try:
            stmt = select(QuestionRunTime).where(
                QuestionRunTime.question_id == question_id,
            )
            if not include_disabled:
                stmt = stmt.where(QuestionRunTime.enabled)
            return list(self._session.exec(stmt).all())

        except SQLAlchemyError as e:
            logger.exception(
                "Failed to list question runtimes for question_id=%s", question_id
            )
            raise QuestionRuntimeReadError(
                f"Failed to list question runtimes for question {question_id}"
            ) from e

    async def get_for_language(
        self, question_id: UUID, language: RuntimeLanguage
    ) -> QuestionRunTime | None:
        """Return the enabled runtime for a question and language, if one exists."""
        try:
            stmt = select(QuestionRunTime).where(
                QuestionRunTime.question_id == question_id,
                QuestionRunTime.language == language,
                QuestionRunTime.enabled,
            )
            return self._session.exec(stmt).first()
        except SQLAlchemyError as e:
            logger.exception(
                "Failed to get question runtime for question_id=%s language=%s",
                question_id,
                language,
            )
            raise QuestionRuntimeReadError(
                f"Failed to get question runtime for question {question_id} and language {language}. Error {e}"
            ) from e

    async def get_default(self, question_id: UUID) -> QuestionRunTime | None:
        """Return the enabled default runtime for a question, if one exists."""
        try:
            statement = select(QuestionRunTime).where(
                QuestionRunTime.question_id == question_id,
                QuestionRunTime.is_default == True,  # noqa: E712
                QuestionRunTime.enabled == True,  # noqa: E712
            )
            return self._session.exec(statement).first()
        except SQLAlchemyError as e:
            logger.exception(
                "Failed to get default question runtime for question_id=%s", question_id
            )
            raise QuestionRuntimeReadError(
                f"Failed to get default question runtime for question {question_id}"
            ) from e
