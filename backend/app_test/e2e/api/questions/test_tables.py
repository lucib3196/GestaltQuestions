from uuid import uuid4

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
from backend.api.dependencies.users import get_current_user_id
from backend.resources import AccessLevel, ResourceAccess, ResourceStatus

TABLES = "/questions/tables"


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
    for path in (
        "search",
        "shared-by-me/search",
        "shared-with-me/search",
        "collections/search",
    ):
        assert api_client.post(f"{TABLES}/{path}", json={}).status_code == 401
    assert (
        api_client.post("/developer/tables/questions/published/search").status_code
        == 404
    )

    overrides = api_client.app.dependency_overrides
    overrides[get_current_user_id] = lambda: str(student_user.id)
    assert api_client.post(f"{TABLES}/search").status_code == 403

    overrides[get_current_user_id] = lambda: str(dev_owner.user.id)
    owned = api_client.post(f"{TABLES}/search")
    assert owned.status_code == 200
    assert [row["question_id"] for row in owned.json()] == [str(question.id)]
    assert "owner_id" not in owned.json()[0]
    outgoing = api_client.post(f"{TABLES}/shared-by-me/search")
    assert outgoing.status_code == 200
    assert [row["question_id"] for row in outgoing.json()] == [str(question.id)]
    assert outgoing.json()[0]["member_ids"] == [str(dev_other.user.id)]

    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    incoming = api_client.post(f"{TABLES}/shared-with-me/search")
    assert incoming.status_code == 200
    assert [row["question_id"] for row in incoming.json()] == [str(question.id)]
    assert incoming.json()[0]["granted_by_email"] == dev_owner.user.email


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
