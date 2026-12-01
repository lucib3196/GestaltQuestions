from backend.developer.questions.actions import DeveloperQuestionAction
from backend.developer.questions.authorizer import DeveloperQuestionAuthorizer

from backend.accounts import User
from backend.question import Question
from backend.question.export import QuestionDownload, QuestionDownloadPayload
from backend.shared import ID


class DeveloperDownloadService:
    """Prepare downloadable developer-owned resources."""

    def __init__(
        self, downloader: QuestionDownload, authorizer: DeveloperQuestionAuthorizer
    ) -> None:
        self._downloader = downloader
        self._authorizer = authorizer

    async def download_question(
        self, user: User | ID, question: Question | ID
    ) -> QuestionDownloadPayload:
        await self._authorizer.require_action(
            user, question, DeveloperQuestionAction.DOWNLOAD
        )
        return await self._downloader.download(question)

    async def download_question_file(
        self, user: User | ID, question: Question | ID, filename: str
    ):
        await self._authorizer.require_action(
            user, question, DeveloperQuestionAction.DOWNLOAD
        )
        return await self._downloader.download_file(question, filename)

    @staticmethod
    def _resolve_question_id(question: Question | ID) -> ID:
        if isinstance(question, Question):
            return question.id
        return question
