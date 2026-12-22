from backend.api.dependencies.users import get_current_user_id
from backend.collections.models import QuestionCollectionCreate


def test_get_collection_detail_read_includes_question_ids(
    api_client,
    collection_manager,
    dev_owner_with_question,
) -> None:
    owner = dev_owner_with_question
    question = owner.question
    _, collection = collection_manager.create(
        owner.profile, QuestionCollectionCreate(title="Detail Collection")
    )
    collection_manager.add_question(owner.profile, collection.id, question.id)
    api_client.app.dependency_overrides[get_current_user_id] = lambda: str(
        owner.user.id
    )

    response = api_client.get(f"/collections/{collection.id}")

    assert response.status_code == 200
    detail = response.json()
    assert detail["id"] == str(collection.id)
    assert detail["title"] == "Detail Collection"
    assert detail["question_ids"] == [str(question.id)]
