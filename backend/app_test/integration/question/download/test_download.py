import json

import pytest
from sqlmodel import Session

from app_test.factories.question_factory import MakeQuestionPayload
from app_test.support.actors import DeveloperActor
from backend.question.download.download import QuestionDownload
from backend.question.manager import QuestionManager
from backend.question.repository import QuestionRepository
from backend.runtime import RuntimeLanguage
from backend.runtime.models import QuestionRuntime
from backend.runtime.repository import QuestionRuntimeRepository


@pytest.fixture
def downloader(
    question_manager: QuestionManager,
    question_repository: QuestionRepository,
    db_session: Session,
) -> QuestionDownload:
    return QuestionDownload(
        question_manager.storage,
        question_repository,
        QuestionRuntimeRepository(db_session),
    )


@pytest.mark.asyncio
async def test_download_prepares_zip_payload(
    db_session: Session,
    question_manager: QuestionManager,
    make_question_payload: MakeQuestionPayload,
    downloader: QuestionDownload,
    dev_owner: DeveloperActor,
) -> None:
    payload = make_question_payload()
    _, question = await question_manager.create_with_files(
        dev_owner.profile,
        payload.question,
        payload.files or [],
    )
    db_session.add_all(
        [
            QuestionRuntime(
                question_id=question.id,
                language=RuntimeLanguage.PYTHON,
                entry="generate.py",
                enabled=True,
            ),
            QuestionRuntime(
                question_id=question.id,
                language=RuntimeLanguage.JAVASCRIPT,
                entry="generate.js",
                enabled=False,
            ),
        ]
    )
    db_session.commit()

    download = await downloader.download(question.id)

    assert download.question_id == question.id
    assert download.folder_name == question.title
    assert download.files["question.html"] == b"<p>Question</p>"
    assert download.files["solution.html"] == b"<p>Solution</p>"
    assert json.loads(download.files["meta.json"].decode("utf-8")) == {
        "difficulty": "easy"
    }
    assert "image.png" in download.files

    info = json.loads(download.files["info2.json"].decode("utf-8"))
    assert info["id"] == str(question.id)
    assert info["title"] == question.title
    assert set(info["codelang"]) == {RuntimeLanguage.PYTHON, RuntimeLanguage.JAVASCRIPT}


@pytest.mark.asyncio
async def test_download_file_returns_single_file_content(
    question_manager: QuestionManager,
    make_question_payload: MakeQuestionPayload,
    downloader: QuestionDownload,
    dev_owner: DeveloperActor,
) -> None:
    payload = make_question_payload()
    _, question = await question_manager.create_with_files(
        dev_owner.profile,
        payload.question,
        payload.files or [],
    )

    content = await downloader.download_file(question.id, "solution.html")

    assert content == b"<p>Solution</p>"


@pytest.mark.asyncio
async def test_download_file_returns_empty_bytes_when_file_is_missing(
    question_manager: QuestionManager,
    make_question_payload: MakeQuestionPayload,
    downloader: QuestionDownload,
    dev_owner: DeveloperActor,
) -> None:
    payload = make_question_payload()
    _, question = await question_manager.create_with_files(
        dev_owner.profile,
        payload.question,
        payload.files or [],
    )

    content = await downloader.download_file(question.id, "missing.html")

    assert content == b""
