"""Verify anonymous runtime access through publication and real request wiring."""

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app_test.factories.question_factory import MakeQuestion
from backend.api.dependencies import get_app_settings
from backend.core.config import get_settings
from backend.question.models import Question
from backend.resources import Resource, ResourceStatus, ResourceType
from backend.runtime import RuntimeLanguage
from backend.runtime.models import QuestionRuntime
from backend.sandbox_client import SandboxClient
from backend.storage import Storage


@pytest.fixture(autouse=True)
def configure_runtime_settings(api_client: TestClient) -> None:
    """Configure the runner without contacting a live sandbox."""
    settings = get_settings().model_copy(update={"SANDBOX_URL": "http://sandbox.test"})
    api_client.app.dependency_overrides[get_app_settings] = lambda: settings


@pytest.fixture
def public_question(make_question: MakeQuestion, raw_storage: Storage) -> Question:
    """Persist a published static question and its templates."""
    storage_path = raw_storage.create_dir(f"public-runtimes/{uuid4()}").rstrip("/")
    raw_storage.write(f"{storage_path}/question.html", "<p>Static question</p>")
    raw_storage.write(f"{storage_path}/solution.html", "<p>Static solution</p>")
    return make_question(
        status=ResourceStatus.PUBLISHED,
        storage_type=raw_storage.get_storage_type(),
        storage_path=storage_path,
    )


def test_anonymous_static_execution_returns_saved_templates(
    api_client: TestClient,
    public_question: Question,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Render a published static question without authentication or sandbox calls."""
    sandbox = AsyncMock()
    monkeypatch.setattr(SandboxClient, "execute", sandbox)

    response = api_client.post(
        f"/public/questions/{public_question.id}/runtimes/execute"
    )

    assert response.status_code == 200
    assert response.json()["qmeta"]["id"] == str(public_question.id)
    assert response.json()["question_html"] == "<p>Static question</p>"
    assert response.json()["solution_html"] == "<p>Static solution</p>"
    sandbox.assert_not_awaited()


@pytest.mark.parametrize("language", [None, "python", "javascript"])
def test_anonymous_execution_selects_default_or_requested_language(
    api_client: TestClient,
    public_question: Question,
    db_session: Session,
    raw_storage: Storage,
    monkeypatch: pytest.MonkeyPatch,
    language: str | None,
) -> None:
    """Execute the enabled language and render the sandbox output."""
    public_question.isAdaptive = True
    db_session.add(public_question)
    db_session.add_all(
        [
            QuestionRuntime(
                question_id=public_question.id,
                language=runtime_language,
                entry=entry,
                is_default=runtime_language == RuntimeLanguage.PYTHON,
            )
            for runtime_language, entry in [
                (RuntimeLanguage.PYTHON, "server.py"),
                (RuntimeLanguage.JAVASCRIPT, "server.js"),
            ]
        ]
    )
    db_session.commit()
    raw_storage.write(
        f"{public_question.storage_path}/question.html", "<p>{{params.value}}</p>"
    )
    raw_storage.write(
        f"{public_question.storage_path}/solution.html", "{{correct_answers.result}}"
    )
    raw_storage.write(f"{public_question.storage_path}/server.py", "# generator")
    raw_storage.write(f"{public_question.storage_path}/server.js", "// generator")
    sandbox = AsyncMock(
        return_value={
            "output": {"params": {"value": 3}, "correct_answers": {"result": 7}},
            "logs": ["generated"],
        }
    )
    monkeypatch.setattr(SandboxClient, "execute", sandbox)

    response = api_client.post(
        f"/public/questions/{public_question.id}/runtimes/execute",
        params={"language": language} if language else {},
    )

    assert response.status_code == 200
    assert response.json()["question_html"] == "<p>3</p>"
    assert response.json()["solution_html"] == "7"
    assert response.json()["logs"] == ["generated"]
    sandbox.assert_awaited_once()
    assert sandbox.await_args.args[0]["language"] == (language or "python")


def test_public_discovery_excludes_disabled_runtimes(
    api_client: TestClient,
    public_question: Question,
    db_session: Session,
) -> None:
    """Keep disabled runtimes out of anonymous discovery even if requested."""
    db_session.add_all(
        [
            QuestionRuntime(
                question_id=public_question.id,
                language=RuntimeLanguage.PYTHON,
                entry="server.py",
                is_default=True,
            ),
            QuestionRuntime(
                question_id=public_question.id,
                language=RuntimeLanguage.JAVASCRIPT,
                entry="server.js",
                enabled=False,
            ),
        ]
    )
    db_session.commit()

    response = api_client.get(
        f"/public/questions/{public_question.id}/runtimes/",
        params={"include_disabled": True},
    )

    assert response.status_code == 200
    assert [runtime["language"] for runtime in response.json()] == ["python"]
    assert response.json()[0]["is_default"] is True


@pytest.mark.parametrize("method,suffix", [("GET", "/"), ("POST", "/execute")])
@pytest.mark.parametrize("status", [ResourceStatus.DRAFT, ResourceStatus.ARCHIVED])
def test_unpublished_questions_are_denied(
    api_client: TestClient,
    public_question: Question,
    db_session: Session,
    method: str,
    suffix: str,
    status: ResourceStatus,
) -> None:
    """Reject unpublished questions before discovery or execution."""
    resource = db_session.get(Resource, public_question.id)
    assert resource is not None
    resource.status = status
    db_session.add(resource)
    db_session.commit()

    response = api_client.request(
        method, f"/public/questions/{public_question.id}/runtimes{suffix}"
    )

    assert response.status_code == 403


@pytest.mark.parametrize("method,suffix", [("GET", "/"), ("POST", "/execute")])
@pytest.mark.parametrize("wrong_type", [False, True], ids=["missing", "collection"])
def test_missing_or_wrong_type_resources_are_denied(
    api_client: TestClient,
    db_session: Session,
    method: str,
    suffix: str,
    wrong_type: bool,
) -> None:
    """Require a published question resource rather than any published resource."""
    question_id = uuid4()
    if wrong_type:
        db_session.add(
            Resource(
                id=question_id,
                type=ResourceType.COLLECTION,
                status=ResourceStatus.PUBLISHED,
            )
        )
        db_session.commit()

    response = api_client.request(
        method, f"/public/questions/{question_id}/runtimes{suffix}"
    )

    assert response.status_code == 403


def test_management_execution_still_requires_authentication(
    api_client: TestClient, public_question: Question
) -> None:
    """Keep the existing management endpoint authenticated."""
    response = api_client.post(f"/questions/{public_question.id}/runtimes/execute")

    assert response.status_code == 401
