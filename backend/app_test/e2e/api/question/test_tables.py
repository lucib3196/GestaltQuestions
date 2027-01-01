from datetime import UTC, datetime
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
from backend.accounts import User
from backend.api.accounts.dependencies import get_current_user_id
from backend.collections.models import QuestionCollectionLink
from backend.question.models import QuestionBookmark
from backend.resources import AccessLevel, ResourceAccess, ResourceStatus

TABLES = "/questions/tables"
BASE_ROW_FIELDS = {
    "question_id",
    "title",
    "isAdaptive",
    "ai_generated",
    "status",
    "topics",
    "question_type",
    "available_runtimes",
    "created_at",
    "updated_at",
}


def test_question_table_routes_resolve_with_the_expected_authentication(
    api_client: TestClient,
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    student_user: User,
    make_table_question: MakeTableQuestion,
) -> None:
    question = make_table_question(
        dev_owner.profile.id, status=ResourceStatus.PUBLISHED
    )
    db_session.add(
        ResourceAccess(
            resource_id=question.id,
            granted_by_id=dev_owner.profile.id,
            granted_to_id=dev_other.profile.id,
            access_level=AccessLevel.VIEW,
        )
    )
    db_session.commit()

    published = api_client.post(f"{TABLES}/published/search")
    assert published.status_code == 200
    assert [row["question_id"] for row in published.json()] == [str(question.id)]
    assert set(published.json()[0]) == BASE_ROW_FIELDS | {
        "created_by_email",
        "user_id",
        "institution",
    }
    for path in (
        "search",
        "shared-by-me/search",
        "shared-with-me/search",
        "collections/search",
        "accessible/search",
        "bookmarked/search",
    ):
        assert api_client.post(f"{TABLES}/{path}", json={}).status_code == 401
    assert (
        api_client.post("/developer/tables/questions/published/search").status_code
        == 404
    )

    overrides = api_client.app.dependency_overrides
    overrides[get_current_user_id] = lambda: str(student_user.id)
    assert api_client.post(f"{TABLES}/search").status_code == 403
    assert api_client.post(f"{TABLES}/shared-with-me/search").status_code == 403

    overrides[get_current_user_id] = lambda: str(dev_owner.user.id)
    owned = api_client.post(f"{TABLES}/search")
    assert owned.status_code == 200
    assert [row["question_id"] for row in owned.json()] == [str(question.id)]
    assert set(owned.json()[0]) == BASE_ROW_FIELDS
    outgoing = api_client.post(f"{TABLES}/shared-by-me/search")
    assert outgoing.status_code == 200
    assert [row["question_id"] for row in outgoing.json()] == [str(question.id)]
    assert outgoing.json()[0]["member_ids"] == [str(dev_other.user.id)]
    assert set(outgoing.json()[0]) == BASE_ROW_FIELDS | {
        "access_levels",
        "granted_by_email",
        "granted_to_emails",
        "shared_at",
        "member_ids",
    }

    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    incoming = api_client.post(f"{TABLES}/shared-with-me/search")
    assert incoming.status_code == 200
    assert [row["question_id"] for row in incoming.json()] == [str(question.id)]
    assert incoming.json()[0]["granted_by_email"] == dev_owner.user.email
    assert incoming.headers["cache-control"] == "private, no-store"
    assert incoming.json()[0]["access"] == {
        "direct": "view",
        "effective": "view",
        "source": "direct",
        "paths": [],
    }
    personal = api_client.get(f"/questions/{question.id}/access/me")
    assert personal.json() == {**incoming.json()[0]["access"], "published": True}
    assert set(incoming.json()[0]) == BASE_ROW_FIELDS | {
        "access",
        "access_levels",
        "granted_by_email",
        "granted_to_emails",
        "shared_at",
    }


def test_collection_search_requires_both_collection_and_question_visibility(
    api_client: TestClient,
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    student_user: User,
    make_table_question: MakeTableQuestion,
    make_table_collection: MakeTableCollection,
) -> None:
    owner_id = dev_owner.profile.id
    draft = make_table_question(owner_id, title="Linked draft")
    make_table_question(owner_id, title="Unlinked draft")
    private = make_table_collection(owner_id, draft)
    published = make_table_question(owner_id, status=ResourceStatus.PUBLISHED)
    public = make_table_collection(
        owner_id, draft, published, status=ResourceStatus.PUBLISHED
    )
    path = f"{TABLES}/collections/search"
    private_params = {"collection_id": str(private.id)}
    public_params = {"collection_id": str(public.id)}

    overrides = api_client.app.dependency_overrides
    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    assert api_client.post(path, json={}).status_code == 422
    assert (
        api_client.post(path, json={"collection_id": str(uuid4())}).status_code == 404
    )
    assert api_client.post(path, json=private_params).status_code == 403

    db_session.add(
        ResourceAccess(
            resource_id=private.id,
            granted_by_id=owner_id,
            granted_to_id=dev_other.profile.id,
            access_level=AccessLevel.VIEW,
        )
    )
    db_session.commit()
    response = api_client.post(path, json=private_params)
    assert response.status_code == 200
    assert response.json() == []

    db_session.add(
        ResourceAccess(
            resource_id=draft.id,
            granted_by_id=owner_id,
            granted_to_id=dev_other.profile.id,
            access_level=AccessLevel.VIEW,
        )
    )
    db_session.commit()
    response = api_client.post(path, json=private_params)
    assert [row["question_id"] for row in response.json()] == [str(draft.id)]

    overrides[get_current_user_id] = lambda: str(student_user.id)
    assert api_client.post(path, json=private_params).status_code == 403
    response = api_client.post(path, json=public_params)
    assert response.status_code == 200
    assert [row["question_id"] for row in response.json()] == [str(published.id)]
    assert api_client.post(path, json={**public_params, "status": "draft"}).json() == []


def test_accessible_and_bookmarked_search_use_the_authenticated_readers_context(
    api_client: TestClient,
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    student_user: User,
    make_table_question: MakeTableQuestion,
    make_table_collection: MakeTableCollection,
) -> None:
    """The new lists include inherited visibility and bind bookmarks to the account."""
    owner_id = dev_owner.profile.id
    reader_id = dev_other.profile.id
    published = make_table_question(owner_id, status=ResourceStatus.PUBLISHED)
    owned = make_table_question(reader_id)
    direct = make_table_question(owner_id)
    inherited = make_table_question(owner_id)
    hidden = make_table_question(owner_id)
    collection = make_table_collection(reader_id, inherited)
    link = db_session.get(
        QuestionCollectionLink,
        {"question_id": inherited.id, "collection_id": collection.id},
    )
    assert link is not None
    link.contributed_by_id = owner_id
    db_session.add(
        ResourceAccess(
            resource_id=direct.id,
            granted_by_id=owner_id,
            granted_to_id=reader_id,
            access_level=AccessLevel.VIEW,
        )
    )
    db_session.add_all(
        [
            QuestionBookmark(
                user_id=dev_other.user.id,
                question_id=published.id,
                created_at=datetime(2026, 1, 1, tzinfo=UTC),
            ),
            QuestionBookmark(
                user_id=dev_other.user.id,
                question_id=inherited.id,
                created_at=datetime(2026, 1, 2, tzinfo=UTC),
            ),
            QuestionBookmark(user_id=dev_owner.user.id, question_id=hidden.id),
            QuestionBookmark(user_id=student_user.id, question_id=published.id),
            QuestionBookmark(user_id=student_user.id, question_id=hidden.id),
        ]
    )
    db_session.commit()
    overrides = api_client.app.dependency_overrides
    overrides[get_current_user_id] = lambda: str(dev_other.user.id)

    accessible = api_client.post(f"{TABLES}/accessible/search")
    assert accessible.status_code == 200
    assert {row["question_id"] for row in accessible.json()} == {
        str(question.id) for question in (published, owned, direct, inherited)
    }
    assert all(set(row) == BASE_ROW_FIELDS for row in accessible.json())
    bookmarked = api_client.post(f"{TABLES}/bookmarked/search")
    assert bookmarked.status_code == 200
    assert [row["question_id"] for row in bookmarked.json()] == [
        str(inherited.id),
        str(published.id),
    ]
    assert all(set(row) == BASE_ROW_FIELDS for row in bookmarked.json())
    for path in ("accessible/search", "bookmarked/search"):
        response = api_client.post(
            f"{TABLES}/{path}",
            json={"question_ids": [str(hidden.id)], "user_id": str(dev_owner.user.id)},
        )
        assert response.status_code == 200
        assert response.json() == []

    overrides[get_current_user_id] = lambda: str(student_user.id)
    for path in ("accessible/search", "bookmarked/search"):
        response = api_client.post(f"{TABLES}/{path}")
        assert response.status_code == 200
        assert [row["question_id"] for row in response.json()] == [str(published.id)]


@pytest.mark.parametrize(
    ("role", "effective", "source"),
    [
        (AccessLevel.VIEW, "edit", "collection"),
        (AccessLevel.EDIT, "edit", "direct"),
        (AccessLevel.FULL, "full", "direct"),
    ],
)
def test_incoming_access_matches_my_access_until_last_share_is_removed(
    api_client: TestClient,
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_table_question: MakeTableQuestion,
    make_table_collection: MakeTableCollection,
    role: AccessLevel,
    effective: str,
    source: str,
) -> None:
    """Keep the published question only while a qualifying permission remains."""
    owner = dev_owner.profile.id
    actor = dev_other.profile.id
    question = make_table_question(
        owner, title="Beam Deflection", status=ResourceStatus.PUBLISHED
    )
    collection = make_table_collection(owner)
    collection.title = "Structural Mechanics"
    direct = ResourceAccess(
        resource_id=question.id,
        granted_to_id=actor,
        granted_by_id=None if role == AccessLevel.EDIT else owner,
        access_level=role,
    )
    shared = ResourceAccess(
        resource_id=collection.id,
        granted_to_id=actor,
        granted_by_id=owner,
        access_level=AccessLevel.EDIT,
    )
    db_session.add_all(
        [
            direct,
            shared,
            QuestionCollectionLink(
                question_id=question.id,
                collection_id=collection.id,
                contributed_by_id=owner,
            ),
        ]
    )
    db_session.commit()
    overrides = api_client.app.dependency_overrides
    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    search = f"{TABLES}/shared-with-me/search"
    params = {"question_id": str(question.id)}

    def incoming() -> dict:
        """Compare the complete incoming explanation with the personal route."""
        response = api_client.post(search, json=params)
        assert response.status_code == 200
        (row,) = response.json()
        assert row["question_id"] == str(question.id)
        personal = api_client.get(f"/questions/{question.id}/access/me")
        assert personal.status_code == 200
        assert personal.json() == {**row["access"], "published": True}
        assert row["access"]["paths"] == [
            {"id": str(collection.id), "title": "Structural Mechanics", "level": "edit"}
        ]
        return row

    mixed = incoming()
    assert mixed["access_levels"] == [role.value]
    assert mixed["access"]["direct"] == role.value
    assert mixed["access"]["effective"] == effective
    assert mixed["access"]["source"] == source
    expected_grantor = None if role == AccessLevel.EDIT else dev_owner.user.email
    assert mixed["granted_by_email"] == expected_grantor
    assert mixed["granted_to_emails"] == [dev_other.user.email]
    assert mixed["shared_at"] is not None

    db_session.delete(direct)
    db_session.commit()
    inherited = incoming()
    assert inherited["access"]["direct"] is None
    assert inherited["access"]["effective"] == "edit"
    assert inherited["access"]["source"] == "collection"
    assert inherited["access_levels"] == []
    assert inherited["granted_to_emails"] == []
    assert inherited["granted_by_email"] is None
    assert inherited["shared_at"] is None

    db_session.delete(shared)
    db_session.commit()
    assert api_client.post(search, json=params).json() == []
