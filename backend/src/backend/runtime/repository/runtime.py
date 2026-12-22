from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select

from backend.core import logger
from backend.repository import SQLModelRepository
from backend.runtime.configuration import RuntimeConfigUpdate, RuntimeLanguage
from backend.runtime.exceptions import QuestionRuntimeReadError
from backend.runtime.models import QuestionRuntime


class QuestionRuntimeRepository(
    SQLModelRepository[QuestionRuntime, RuntimeConfigUpdate]
):
    """Persist runtime configurations within the caller's transaction."""

    def __init__(self, session: Session) -> None:
        """Bind persistence to the caller's session."""
        super().__init__(session, QuestionRuntime)

    async def list_for_question(
        self, question_id: UUID, *, include_disabled: bool = False
    ) -> Sequence[QuestionRuntime]:
        """Return a question's runtimes, limited to enabled ones by default."""
        try:
            stmt = select(QuestionRuntime).where(
                QuestionRuntime.question_id == question_id,
            )
            if not include_disabled:
                stmt = stmt.where(QuestionRuntime.enabled)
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
    ) -> QuestionRuntime | None:
        """Return the enabled runtime for a question and language, if one exists."""
        try:
            stmt = select(QuestionRuntime).where(
                QuestionRuntime.question_id == question_id,
                QuestionRuntime.language == language,
                QuestionRuntime.enabled,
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

    async def get_default(self, question_id: UUID) -> QuestionRuntime | None:
        """Return the enabled default runtime for a question, if one exists."""
        try:
            statement = select(QuestionRuntime).where(
                QuestionRuntime.question_id == question_id,
                QuestionRuntime.is_default,
                QuestionRuntime.enabled,
            )
            return self._session.exec(statement).first()
        except SQLAlchemyError as e:
            logger.exception(
                "Failed to get default question runtime for question_id=%s", question_id
            )
            raise QuestionRuntimeReadError(
                f"Failed to get default question runtime for question {question_id}"
            ) from e
