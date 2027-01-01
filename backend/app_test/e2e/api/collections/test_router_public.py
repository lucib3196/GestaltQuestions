from fastapi.testclient import TestClient

from app_test.factories.user_factory import MakeUser
from app_test.support.actors import DeveloperActor
from app_test.support.tables import (
    MakeTableCollection,
    make_table_collection as make_table_collection,
)
from backend.api.accounts.dependencies import get_current_user_id
from backend.resources import ResourceStatus


def test_public_collection_search_returns_empty_list_when_none_are_published(
    api_client: TestClient,
    dev_owner: DeveloperActor,
) -> None:
    api_client.app.dependency_overrides[get_current_user_id] = lambda: str(
        dev_owner.user.id
    )

    response = api_client.get("/collections/public/search")

    assert response.status_code == 200
    assert response.json() == []


def test_collection_bookmarks_returns_empty_list_when_none_are_saved(
    api_client: TestClient,
    dev_owner: DeveloperActor,
) -> None:
    api_client.app.dependency_overrides[get_current_user_id] = lambda: str(
        dev_owner.user.id
    )

    response = api_client.get("/collections/bookmarks")

    assert response.status_code == 200
    assert response.json() == []


def test_non_developer_can_bookmark_published_collection(
    api_client: TestClient,
    dev_owner: DeveloperActor,
    make_user: MakeUser,
    make_table_collection: MakeTableCollection,
) -> None:
    regular_user = make_user()
    published_collection = make_table_collection(
        dev_owner.profile.id, status=ResourceStatus.PUBLISHED
    )
    api_client.app.dependency_overrides[get_current_user_id] = lambda: str(
        regular_user.id
    )

    add_response = api_client.put(f"/collections/{published_collection.id}/bookmark")
    list_response = api_client.get("/collections/bookmarks")

    assert add_response.status_code == 200
    assert add_response.json() is True
    assert list_response.status_code == 200
    assert [item["id"] for item in list_response.json()] == [
        str(published_collection.id)
    ]
