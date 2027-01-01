"""Verify runtime management through the authenticated API."""

from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app_test.factories.question_factory import MakeQuestion
from app_test.support.actors import DeveloperActor
from backend.api.accounts.dependencies import get_current_user_id
from backend.storage import Storage


def test_sync_and_manual_configuration_use_only_filenames(
    api_client: TestClient,
    dev_owner: DeveloperActor,
    make_question: MakeQuestion,
    raw_storage: Storage,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Discover server.py and save an alternative entry without reading either file."""
    path = raw_storage.create_dir(f"runtime-management/{uuid4()}").rstrip("/")
    for name in ("server.py", "server2.py", "config.json"):
        raw_storage.write(f"{path}/{name}", "unused")
    question = make_question(
        dev_owner.profile,
        isAdaptive=True,
        storage_type=raw_storage.get_storage_type(),
        storage_path=path,
    )
    api_client.app.dependency_overrides[get_current_user_id] = lambda: str(
        dev_owner.user.id
    )
    read = Mock(side_effect=AssertionError("Unexpected file read"))
    monkeypatch.setattr(raw_storage, "read", read)
    url = f"/questions/{question.id}/runtimes/"

    inferred = api_client.post(f"{url}sync-from-files")
    assert inferred.status_code == 200, inferred.text
    assert [row["entry"] for row in inferred.json()] == ["server.py"]

    manual = api_client.put(url, json=[{"language": "python", "entry": "server2.py"}])
    assert manual.status_code == 200, manual.text
    assert manual.json()[0]["entry"] == "server2.py"
    assert manual.json()[0]["id"] == inferred.json()[0]["id"]
    read.assert_not_called()


@pytest.fixture
def runtime_url(
    api_client: TestClient,
    dev_owner: DeveloperActor,
    make_question: MakeQuestion,
    raw_storage: Storage,
) -> str:
    """Create an editable question with both generators and a custom Python file."""
    path = raw_storage.create_dir(f"runtime-management/{uuid4()}").rstrip("/")
    for name in ("server.py", "server.js", "custom.py"):
        raw_storage.write(f"{path}/{name}", "unused")
    question = make_question(
        dev_owner.profile,
        isAdaptive=True,
        storage_type=raw_storage.get_storage_type(),
        storage_path=path,
    )
    api_client.app.dependency_overrides[get_current_user_id] = lambda: str(
        dev_owner.user.id
    )
    return f"/questions/{question.id}/runtimes"


def test_individual_runtime_operations(
    api_client: TestClient, runtime_url: str
) -> None:
    """Change defaults, customize Python and restore discovery without changing JS."""
    python = f"{runtime_url}/python"
    assert api_client.put(f"{python}/default").status_code == 422
    response = api_client.post(f"{runtime_url}/sync-from-files")
    assert response.status_code == 200, response.text
    initial = {row["language"]: row for row in response.json()}
    assert initial["javascript"]["is_default"]

    for language in ("python", "javascript"):
        response = api_client.put(f"{runtime_url}/{language}/default")
        assert response.status_code == 200, response.text
        for row in response.json():
            assert row == {
                **initial[row["language"]],
                "is_default": row["language"] == language,
            }

    custom = {"entry": "custom.py", "func_name": "custom_generate"}
    response = api_client.put(python, json=custom)
    assert response.status_code == 200, response.text
    configured = {row["language"]: row for row in response.json()}
    assert configured["javascript"] == initial["javascript"]
    assert configured["python"] == {**initial["python"], **custom, "source": "manual"}

    disabled = api_client.put(python, json={**custom, "enabled": False})
    assert disabled.status_code == 200, disabled.text
    assert api_client.put(f"{python}/default").status_code == 422
    reset = api_client.post(f"{python}/reset")
    assert reset.status_code == 200, reset.text
    assert {row["language"]: row for row in reset.json()} == initial


def test_runtime_changes_require_edit_access(
    api_client: TestClient, runtime_url: str, dev_other: DeveloperActor
) -> None:
    """Reject all individual write operations for an unauthorized developer."""
    api_client.app.dependency_overrides[get_current_user_id] = lambda: str(
        dev_other.user.id
    )
    python = f"{runtime_url}/python"
    assert api_client.put(python, json={"entry": "server.py"}).status_code == 403
    assert api_client.put(f"{python}/default").status_code == 403
    assert api_client.post(f"{python}/reset").status_code == 403
