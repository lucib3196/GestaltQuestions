import pytest

from backend.api.dependencies.users import get_current_user_id
from backend.collections.exceptions import QuestionCollectionOperationError
from backend.collections.models import QuestionCollectionCreate


def test_add_question(collection_manager, dev_owner_with_question) -> None:
    profile = dev_owner_with_question.profile
    question = dev_owner_with_question.question
    _, collection = collection_manager.create(
        profile, QuestionCollectionCreate(title="MyCollection")
    )
    link = collection_manager.add_question(profile, collection.id, question.id)
    assert link.question_id == question.id
    assert link.collection_id == collection.id


def test_get_all_questions_returns_added_questions(
    collection_manager,
    dev_owner,
    make_question,
) -> None:
    profile = dev_owner.profile
    _, collection = collection_manager.create(
        profile, QuestionCollectionCreate(title="Practice")
    )
    question_1 = make_question(profile, title="Question 1")
    question_2 = make_question(profile, title="Question 2")
    unrelated_question = make_question(profile, title="Unrelated")

    collection_manager.add_question(profile, collection.id, question_1.id)
    collection_manager.add_question(profile, collection.id, question_2.id)

    questions = collection_manager.get_questions_in_collection(profile, collection.id)

    question_ids = {question.id for question in questions}
    assert question_ids == {question_1.id, question_2.id}
    assert unrelated_question.id not in question_ids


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


def test_remove_question_unlinks_question_from_collection(
    collection_manager,
    dev_owner_with_question,
) -> None:
    profile = dev_owner_with_question.profile
    question = dev_owner_with_question.question
    _, collection = collection_manager.create(
        profile, QuestionCollectionCreate(title="Removable Collection")
    )
    collection_manager.add_question(profile, collection.id, question.id)

    removed = collection_manager.remove_question(profile, collection.id, question.id)
    questions = collection_manager.get_questions_in_collection(profile, collection.id)

    assert removed is True
    assert questions == []


def test_add_question_raises_when_question_already_in_collection(
    collection_manager,
    dev_owner_with_question,
) -> None:
    profile = dev_owner_with_question.profile
    question = dev_owner_with_question.question
    _, collection = collection_manager.create(
        profile, QuestionCollectionCreate(title="No Duplicates")
    )
    collection_manager.add_question(profile, collection.id, question.id)

    with pytest.raises(QuestionCollectionOperationError):
        collection_manager.add_question(profile, collection.id, question.id)
    assert [
        item.id
        for item in collection_manager.get_questions_in_collection(
            profile, collection.id
        )
    ] == [question.id]
