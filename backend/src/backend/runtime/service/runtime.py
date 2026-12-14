from uuid import UUID

from backend.question.repository import QuestionRepository
from backend.question.storage.storage import QuestionStorage
from backend.runtime.model import QuestionFiles, RenderedQuestionBundle, RuntimeLanguage
from backend.runtime.repository.runtime import QuestionRuntimeRepository


class QuestionRuntime:
    def __init__(
        self,
        questions: QuestionRepository,
        runtimes: QuestionRuntimeRepository,
        storage: QuestionStorage,
    ) -> None:
        self._questions = questions
        self._runtimes = runtimes
        self._storage = storage

    async def prepare(self, qid: UUID, *, language: RuntimeLanguage | None = None):
        question = self._questions.to_read(qid)
        if question is None:
            raise ValueError("Question is None")
        question_files = QuestionFiles.from_file_data(
            await self._storage.load_files(question.id)
        )
        if not question.isAdaptive:
            return RenderedQuestionBundle(
                qmeta=question,
                question_html=question_files.question_html,
                solution_html=question_files.solution_html,
            )
        runtime = (
            await self._runtimes.get_for_language(qid, language)
            if language is not None
            else await self._runtimes.get_default(qid)
        )
        if runtime is None:
            detail = (
                f"No enabled runtime found for language {language}"
                if language is not None
                else "No enabled default runtime found"
            )
            raise ValueError(detail)
        return None
