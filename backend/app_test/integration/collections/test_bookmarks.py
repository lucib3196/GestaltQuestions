import pytest
from sqlmodel import Session

from app_test.support.actors import DeveloperActor
from backend.collections.bookmarks import CollectionBookmarkService
from backend.collections.exceptions import QuestionCollectionNotFoundError
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import QuestionCollectionCreate
from backend.resources import ResourceStatus


@pytest.mark.asyncio
async def test_bookmarks_can_be_added_listed_and_removed(
    db_session: Session,
    collection_manager: CollectionManager,
    dev_owner: DeveloperActor,
) -> None:
    _, collection = collection_manager.create(
        dev_owner.profile, QuestionCollectionCreate(title="Published collection")
    )
    collection_manager.edit(
        dev_owner.profile, collection.id, status=ResourceStatus.PUBLISHED
    )
    bookmarks = CollectionBookmarkService(db_session)

    assert await bookmarks.add_bookmark(dev_owner.user.id, collection.id)
    assert await bookmarks.add_bookmark(dev_owner.user.id, collection.id)
    listed = await bookmarks.list_bookmarks(
        dev_owner.user.id, actor_id=dev_owner.profile.id
    )
    assert [item.id for item in listed] == [collection.id]

    assert await bookmarks.remove_bookmark(dev_owner.user.id, collection.id)
    assert await bookmarks.remove_bookmark(dev_owner.user.id, collection.id)
    assert (
        await bookmarks.list_bookmarks(dev_owner.user.id, actor_id=dev_owner.profile.id)
        == []
    )


@pytest.mark.asyncio
async def test_only_published_collections_can_be_bookmarked(
    db_session: Session,
    collection_manager: CollectionManager,
    dev_owner: DeveloperActor,
) -> None:
    _, collection = collection_manager.create(
        dev_owner.profile, QuestionCollectionCreate(title="Draft collection")
    )

    with pytest.raises(QuestionCollectionNotFoundError):
        await CollectionBookmarkService(db_session).add_bookmark(
            dev_owner.user.id,
            collection.id,
        )
