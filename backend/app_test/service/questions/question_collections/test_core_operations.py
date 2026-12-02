import pytest

from backend.collections.models import (
    QuestionCollection,
    QuestionCollectionCreate,
    QuestionCollectionUpdate,
)

@pytest.mark.parametrize("title", ["Physics", "Math", "Engineering"])
def test_create_collection(collection_manager, title, dev_owner) -> None:
    resource, collection = collection_manager.create(
        dev_owner.profile, QuestionCollectionCreate(title=title)
    )

    assert isinstance(collection, QuestionCollection)
    assert collection.id == resource.id
    assert collection.title == title
    assert resource.owner_id == dev_owner.profile.id
    assert collection.parent_id is None


@pytest.mark.parametrize("title", ["Physics", "Math", "Engineering"])
def test_update_collection(collection_manager, title, dev_owner) -> None:
    profile = dev_owner.profile
    resource, collection = collection_manager.create(
        profile, QuestionCollectionCreate(title="OriginalTitle")
    )
    created_at, updated_at = resource.created_at, resource.updated_at

    updated_resource, updated = collection_manager.edit(
        profile, collection.id, QuestionCollectionUpdate(title=title)
    )

    assert isinstance(updated, QuestionCollection)
    assert updated.id == collection.id == updated_resource.id
    assert updated.title == title
    assert updated_resource.created_at == created_at
    assert updated_resource.updated_at >= updated_at
