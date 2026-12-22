"""Exercise the grant manager and read-only provider through their API wiring."""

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
