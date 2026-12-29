from fastapi.testclient import TestClient

from app_test.support.actors import DeveloperWithQuestion
from backend.api.accounts.dependencies import get_current_user_id


def test_get_collection_detail_read_includes_question_ids(
    api_client: TestClient,
    dev_owner_with_question: DeveloperWithQuestion,
) -> None:
    owner = dev_owner_with_question
    question = owner.question
    api_client.app.dependency_overrides[get_current_user_id] = lambda: str(
        owner.user.id
    )
    created = api_client.post("/collections/", json={"title": "Detail Collection"})
    assert created.status_code == 201
    collection_id = created.json()["id"]
    linked = api_client.post(
        f"/collections/{collection_id}/questions",
        json={"question_id": str(question.id)},
    )
    assert linked.status_code == 201

    response = api_client.get(f"/collections/{collection_id}")

    assert response.status_code == 200
    detail = response.json()
    assert detail["id"] == collection_id
    assert detail["title"] == "Detail Collection"
    assert detail["question_ids"] == [str(question.id)]
