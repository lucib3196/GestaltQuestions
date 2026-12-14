import firebase_admin
from uuid import UUID
from backend.question.repository import QuestionRepository
from backend.runtime.repository.runtime import QuestionRuntimeRepository
from backend.question.storage.storage import QuestionStorage
from backend.runtime.model import RuntimeLanguage


class QuestionRuntime:
    def __init__(
        self,
        questions: QuestionRepository,
        runtimes: QuestionRuntimeRepository,
        storage: QuestionStorage,
    ):
        self._questions = questions
        self._runtimes = runtimes
        self._storage = storage

    async def prepare(self, qid: UUID, *, language: RuntimeLanguage | None = None):
        question = self._questions.get(qid)
        if question is None:
            raise ValueError("Question is None")
        question_files = await self._storage.load_files(question.id)
