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
