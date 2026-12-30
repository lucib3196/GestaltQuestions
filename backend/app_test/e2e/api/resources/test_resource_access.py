"""Exercise the grant manager and read-only provider through their API wiring."""

import pytest
from fastapi.testclient import TestClient

from app_test.support.actors import DeveloperActor, DeveloperWithQuestion
from backend.api.accounts.dependencies import get_current_user_id


def test_grant_changes_reach_the_current_access_provider(
    api_client: TestClient,
    dev_owner_with_question: DeveloperWithQuestion,
    dev_other: DeveloperActor,
) -> None:
    """Read the owner's grant from the recipient's session after each change."""
    owner = dev_owner_with_question
    path = f"/resource-access/{owner.question.id}"
    targets = {"target_user_ids": [str(dev_other.user.id)]}
    overrides = api_client.app.dependency_overrides
    overrides[get_current_user_id] = lambda: str(owner.user.id)
    assert api_client.get(path).json()["source"] == "owner"
    shared = api_client.post(
        "/resource-access/shares/batch",
        json={**targets, "resource_ids": [str(owner.question.id)], "level": "view"},
    )
    assert shared.status_code == 200
    grant_id = shared.json()[0]["id"]
    assert api_client.get("/resource-access/shared-by-me").json()[0]["id"] == grant_id

    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    current = api_client.get(path).json()
    assert current["source"] == "direct"
    assert current["access_level"] == "view"
    assert api_client.get("/resource-access/shared-with-me").json()[0]["id"] == grant_id

    overrides[get_current_user_id] = lambda: str(owner.user.id)
    updated = api_client.patch(
        f"{path}/shares/batch", json={**targets, "level": "edit"}
    )
    assert updated.status_code == 200
    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    assert api_client.get(path).json()["access_level"] == "edit"

    overrides[get_current_user_id] = lambda: str(owner.user.id)
    revoked = api_client.post(f"{path}/shares/batch/revoke", json=targets)
    assert revoked.status_code == 204
    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    assert api_client.get(path).status_code == 403


@pytest.mark.parametrize(
    ("direct", "inherited", "expected", "source"),
    [
        (None, "view", "view", "collection"),
        (None, "full", "edit", "collection"),
        ("view", "edit", "edit", "collection"),
        ("edit", "view", "edit", "direct"),
        ("edit", "edit", "edit", "direct"),
        ("full", "edit", "full", "direct"),
    ],
)
def test_question_access_through_collection(
    api_client: TestClient,
    dev_owner_with_question: DeveloperWithQuestion,
    dev_other: DeveloperActor,
    direct: str | None,
    inherited: str,
    expected: str,
    source: str,
) -> None:
    """Resolve the strongest grant and fall back to collection access on revoke."""
    owner = dev_owner_with_question
    overrides = api_client.app.dependency_overrides
    overrides[get_current_user_id] = lambda: str(owner.user.id)
    created = api_client.post("/collections/", json={"title": "Shared drafts"})
    assert created.status_code == 201
    collection_id = created.json()["id"]
    linked = api_client.post(
        f"/collections/{collection_id}/questions",
        json={"question_id": str(owner.question.id)},
    )
    assert linked.status_code == 201

    question = f"/resource-access/{owner.question.id}"
    collection = f"/resource-access/{collection_id}"
    recipient = f"/shares/{dev_other.user.id}"
    grant = api_client.post(collection + recipient, json={"level": inherited})
    assert grant.status_code == 201
    if direct:
        grant = api_client.post(question + recipient, json={"level": direct})
        assert grant.status_code == 201

    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    assert api_client.get(collection).json()["source"] == "direct"
    current = api_client.get(question)
    assert current.status_code == 200
    assert current.json()["access_level"] == expected
    assert current.json()["source"] == source

    if direct:
        overrides[get_current_user_id] = lambda: str(owner.user.id)
        assert api_client.delete(question + recipient).status_code == 204
        overrides[get_current_user_id] = lambda: str(dev_other.user.id)
        remaining = api_client.get(question).json()
        assert remaining["source"] == "collection"
        assert remaining["access_level"] == inherited

    overrides[get_current_user_id] = lambda: str(owner.user.id)
    assert api_client.delete(collection + recipient).status_code == 204
    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    assert api_client.get(question).status_code == 403


def test_batch_share_cannot_replace_existing_roles(
    api_client: TestClient,
    dev_owner_with_question: DeveloperWithQuestion,
    dev_other: DeveloperActor,
) -> None:
    """Reserve changes to existing grants for explicit owner updates."""
    owner = dev_owner_with_question
    overrides = api_client.app.dependency_overrides
    overrides[get_current_user_id] = lambda: str(owner.user.id)
    created = api_client.post("/collections/", json={"title": "Shared drafts"})
    assert created.status_code == 201
    ids = [str(owner.question.id), created.json()["id"]]
    targets = {"resource_ids": ids, "target_user_ids": [str(dev_other.user.id)]}
    path = "/resource-access/shares/batch"
    assert api_client.post(path, json={**targets, "level": "edit"}).status_code == 200
    duplicate = api_client.post(path, json={**targets, "level": "view"})
    assert duplicate.status_code == 400
    assert "Access already exists" in duplicate.json()["detail"]

    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    for resource_id in ids:
        current = api_client.get(f"/resource-access/{resource_id}")
        assert current.json()["access_level"] == "edit"
    assert api_client.post(path, json={**targets, "level": "full"}).status_code == 403
