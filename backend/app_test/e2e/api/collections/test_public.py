"""Verify anonymous collection browsing and published-only question visibility."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app_test.support.actors import DeveloperActor
from app_test.support.tables import (
    MakeTableCollection,
    MakeTableQuestion,
    make_table_collection as make_table_collection,
    make_table_question as make_table_question,
)
from backend.api.accounts.dependencies import get_current_user_id
from backend.resources import Resource, ResourceStatus

PUBLIC = "/public/collections"


def test_anonymous_search_filters_and_pages_only_published_collections(
    api_client: TestClient,
    db_session: Session,
    dev_owner: DeveloperActor,
    make_table_collection: MakeTableCollection,
) -> None:
    """Browse the public catalog without exposing draft or archived collections."""
    owner_id = dev_owner.profile.id
    first = make_table_collection(owner_id, status=ResourceStatus.PUBLISHED)
    second = make_table_collection(owner_id, status=ResourceStatus.PUBLISHED)
    hidden = [
        make_table_collection(owner_id, status=status)
        for status in (ResourceStatus.DRAFT, ResourceStatus.ARCHIVED)
    ]
    first.title = "Mechanics"
    second.title = "Fluids"
    db_session.add_all([first, second])
    db_session.commit()

    response = api_client.get(f"{PUBLIC}/search")
    assert response.status_code == 200
    assert {row["id"] for row in response.json()} == {str(first.id), str(second.id)}

    filtered = api_client.get(f"{PUBLIC}/search", params={"title": "mechan"})
    assert filtered.status_code == 200
    assert [row["id"] for row in filtered.json()] == [str(first.id)]
    selected = api_client.get(
        f"{PUBLIC}/search", params={"collection_id": str(second.id)}
    )
    assert [row["id"] for row in selected.json()] == [str(second.id)]
    for collection in hidden:
        response = api_client.get(
            f"{PUBLIC}/search", params={"collection_id": str(collection.id)}
        )
        assert response.status_code == 200
        assert response.json() == []

    pages = [
        api_client.get(f"{PUBLIC}/search", params={"limit": 1, "offset": offset})
        for offset in (0, 1)
    ]
    assert all(page.status_code == 200 and len(page.json()) == 1 for page in pages)
    assert pages[0].json()[0]["id"] != pages[1].json()[0]["id"]
    assert api_client.get(f"{PUBLIC}/search", params={"offset": -1}).status_code == 422


@pytest.mark.parametrize("status", list(ResourceStatus))
def test_anonymous_detail_requires_a_published_collection(
    api_client: TestClient,
    dev_owner: DeveloperActor,
    make_table_collection: MakeTableCollection,
    make_table_question: MakeTableQuestion,
    status: ResourceStatus,
) -> None:
    """Hide unpublished collections and unpublished members of public collections."""
    questions = [
        make_table_question(dev_owner.profile.id, status=question_status)
        for question_status in ResourceStatus
    ]
    collection = make_table_collection(dev_owner.profile.id, *questions, status=status)

    response = api_client.get(f"{PUBLIC}/{collection.id}")

    if status != ResourceStatus.PUBLISHED:
        assert response.status_code == 404
        assert response.json() == {"detail": "Collection not found"}
        return
    assert response.status_code == 200
    assert response.json()["id"] == str(collection.id)
    assert response.json()["question_ids"] == [
        str(question.id)
        for question in questions
        if question.resource.status == ResourceStatus.PUBLISHED
    ]


def test_public_detail_rejects_missing_ids_and_other_resource_types(
    api_client: TestClient,
    make_table_question: MakeTableQuestion,
) -> None:
    """Return the same not-found response for missing or non-collection resources."""
    question = make_table_question(status=ResourceStatus.PUBLISHED)
    for resource_id in (uuid4(), question.id):
        response = api_client.get(f"{PUBLIC}/{resource_id}")
        assert response.status_code == 404
        assert response.json() == {"detail": "Collection not found"}


def test_public_responses_do_not_inherit_the_signed_in_owners_permissions(
    api_client: TestClient,
    dev_owner: DeveloperActor,
    make_table_collection: MakeTableCollection,
    make_table_question: MakeTableQuestion,
) -> None:
    """Keep public members published-only while preserving authenticated reads."""
    published = make_table_question(
        dev_owner.profile.id, status=ResourceStatus.PUBLISHED
    )
    draft = make_table_question(dev_owner.profile.id)
    collection = make_table_collection(
        dev_owner.profile.id, published, draft, status=ResourceStatus.PUBLISHED
    )
    path = f"{PUBLIC}/{collection.id}"
    anonymous = api_client.get(path)
    assert anonymous.status_code == 200
    assert anonymous.json()["question_ids"] == [str(published.id)]

    api_client.app.dependency_overrides[get_current_user_id] = lambda: str(
        dev_owner.user.id
    )
    assert api_client.get(path).json() == anonymous.json()
    search = api_client.get(f"{PUBLIC}/search")
    assert search.status_code == 200
    assert search.json()[0]["question_ids"] == [str(published.id)]
    legacy = api_client.get("/collections/public/search")
    assert legacy.status_code == 200
    assert set(legacy.json()[0]["question_ids"]) == {str(published.id), str(draft.id)}


def test_public_visibility_tracks_unpublishing_questions_and_collections(
    api_client: TestClient,
    db_session: Session,
    dev_owner: DeveloperActor,
    make_table_collection: MakeTableCollection,
    make_table_question: MakeTableQuestion,
) -> None:
    """Apply publication changes immediately to public search and details."""
    question = make_table_question(
        dev_owner.profile.id, status=ResourceStatus.PUBLISHED
    )
    collection = make_table_collection(
        dev_owner.profile.id, question, status=ResourceStatus.PUBLISHED
    )
    detail = f"{PUBLIC}/{collection.id}"
    assert api_client.get(detail).json()["question_ids"] == [str(question.id)]

    resource = db_session.get(Resource, question.id)
    assert resource is not None
    resource.status = ResourceStatus.DRAFT
    db_session.commit()
    assert api_client.get(detail).json()["question_ids"] == []
    assert api_client.get(f"{PUBLIC}/search").json()[0]["question_ids"] == []

    resource = db_session.get(Resource, collection.id)
    assert resource is not None
    resource.status = ResourceStatus.ARCHIVED
    db_session.commit()
    assert api_client.get(detail).status_code == 404
    assert api_client.get(f"{PUBLIC}/search").json() == []
