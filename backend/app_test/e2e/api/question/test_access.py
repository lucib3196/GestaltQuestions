"""Exercise question access explanations and direct grant previews."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlmodel import Session

from app_test.factories.developer_factory import MakeDeveloperProfile
from app_test.factories.user_factory import MakeUser
from app_test.support.actors import DeveloperActor, DeveloperWithQuestion
from backend.api.accounts.dependencies import get_current_user_id
from backend.collections.models import Collection, QuestionCollectionLink
from backend.resources import AccessLevel, Resource, ResourceAccess, ResourceType


def test_breakdown_groups_paths_and_separates_direct_grants(
    api_client: TestClient,
    dev_owner_with_question: DeveloperWithQuestion,
    dev_other: DeveloperActor,
) -> None:
    """Keep all visible paths while counting only direct collaborators."""
    owner = dev_owner_with_question
    overrides = api_client.app.dependency_overrides
    overrides[get_current_user_id] = lambda: str(owner.user.id)
    resource = f"/resource-access/{owner.question.id}"
    access = f"/questions/{owner.question.id}/access"
    path = f"{access}/breakdown"
    empty = api_client.get(path)
    assert empty.status_code == 200
    assert "no-store" in empty.headers["cache-control"]
    assert empty.json() == {
        "owner_user_id": str(owner.user.id),
        "published": False,
        "direct_count": 0,
        "people": [],
    }
    assert api_client.get(f"/questions/{uuid4()}/access/breakdown").status_code == 404
    recipient = f"/shares/{dev_other.user.id}"
    for title, level in [("Statics", "full"), ("Dynamics", "view")]:
        created = api_client.post("/collections/", json={"title": title})
        assert created.status_code == 201
        cid = created.json()["id"]
        assert api_client.get(f"/questions/{cid}/access/breakdown").status_code == 404
        link = api_client.post(
            f"/collections/{cid}/questions",
            json={"question_id": str(owner.question.id)},
        )
        assert link.status_code == 201
        grant = api_client.post(
            f"/resource-access/{cid}{recipient}", json={"level": level}
        )
        assert grant.status_code == 201

    assert (
        api_client.post(resource + recipient, json={"level": "view"}).status_code == 201
    )
    result = api_client.get(path).json()
    assert result["direct_count"] == 1
    (person,) = result["people"]
    assert person["user_id"] == str(dev_other.user.id)
    assert person["direct"] == "view"
    assert person["effective"] == "edit"
    assert person["source"] == "collection"
    assert person["source_restricted"] is False
    assert {p["title"]: p["level"] for p in person["paths"]} == {
        "Statics": "edit",
        "Dynamics": "view",
    }
    assert (
        api_client.patch(resource + recipient, json={"level": "edit"}).status_code
        == 200
    )
    assert api_client.get(path).json()["people"][0]["source"] == "direct"
    assert api_client.delete(resource + recipient).status_code == 204
    inherited = api_client.get(path).json()
    assert inherited["direct_count"] == 0
    assert inherited["people"] == [{**person, "direct": None}]

    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    assert api_client.get(path).status_code == 403


def test_breakdown_omits_private_rosters_and_redacts_known_recipients(
    api_client: TestClient,
    db_session: Session,
    dev_owner_with_question: DeveloperWithQuestion,
    dev_other: DeveloperActor,
    make_user: MakeUser,
    make_developer_profile: MakeDeveloperProfile,
) -> None:
    """A contribution can outlive the contributor's own collection access."""
    owner = dev_owner_with_question
    api_client.app.dependency_overrides[get_current_user_id] = lambda: str(
        owner.user.id
    )
    hidden = make_developer_profile(make_user(first_name="Hidden"))
    collection = Resource(type=ResourceType.COLLECTION, owner_id=dev_other.profile.id)
    db_session.add(collection)
    db_session.flush()
    db_session.add(Collection(id=collection.id, title="Private roster"))
    db_session.flush()
    db_session.add_all(
        [
            QuestionCollectionLink(
                question_id=owner.question.id,
                collection_id=collection.id,
                contributed_by_id=owner.profile.id,
            ),
            ResourceAccess(
                resource_id=collection.id,
                granted_to_id=hidden.id,
                access_level=AccessLevel.EDIT,
            ),
        ]
    )
    db_session.commit()
    resource = f"/resource-access/{owner.question.id}"
    access = f"/questions/{owner.question.id}/access"
    path = f"{access}/breakdown"
    assert api_client.get(path).json()["people"] == []

    recipient = f"{resource}/shares/{dev_other.user.id}"
    assert api_client.post(recipient, json={"level": "view"}).status_code == 201
    assert (
        api_client.patch(
            f"/questions/{owner.question.id}", json={"status": "published"}
        ).status_code
        == 200
    )
    result = api_client.get(path)
    assert result.status_code == 200
    assert result.json() == {
        "owner_user_id": str(owner.user.id),
        "published": True,
        "direct_count": 1,
        "people": [
            {
                "user_id": str(dev_other.user.id),
                "name": f"{dev_other.user.first_name} {dev_other.user.last_name}",
                "direct": "view",
                "effective": "edit",
                "source": "collection",
                "source_restricted": True,
                "paths": [],
            }
        ],
    }
    preview = api_client.post(
        f"{access}/share-preview",
        json={"target_user_id": str(dev_other.user.id), "proposed_direct": None},
    )
    assert preview.status_code == 200
    assert preview.json() == {
        "direct": "view",
        "proposed_direct": None,
        "before": "edit",
        "after": "edit",
        "before_source": "collection",
        "after_source": "collection",
        "effective_changed": False,
        "published": True,
        "outcome": "unchanged",
        "source_restricted": True,
        "remaining": [],
    }
    assert (
        api_client.post(
            f"{access}/share-preview",
            json={"target_user_id": str(hidden.user_id), "proposed_direct": None},
        ).status_code
        == 404
    )
    assert api_client.delete(recipient).status_code == 204
    assert api_client.get(path).json()["people"] == []


@pytest.mark.parametrize("published", [False, True])
def test_preview_last_grant_is_read_only(
    api_client: TestClient,
    db_session: Session,
    dev_owner_with_question: DeveloperWithQuestion,
    dev_other: DeveloperActor,
    published: bool,
) -> None:
    """Separate public viewing from grants and never write during preview."""
    owner = dev_owner_with_question
    overrides = api_client.app.dependency_overrides
    overrides[get_current_user_id] = lambda: str(owner.user.id)
    resource = f"/resource-access/{owner.question.id}"
    access = f"/questions/{owner.question.id}/access"
    target = str(dev_other.user.id)
    url = f"{access}/share-preview"
    payload = {"target_user_id": target, "proposed_direct": None}
    if published:
        assert (
            api_client.patch(
                f"/questions/{owner.question.id}", json={"status": "published"}
            ).status_code
            == 200
        )
    assert (
        api_client.post(
            f"{resource}/shares/{target}", json={"level": "full"}
        ).status_code
        == 201
    )
    stored = api_client.get(f"{resource}/shares").json()
    statements: list[str] = []

    def collect_sql(_conn: object, _cursor: object, sql: str, *_args: object) -> None:
        """Capture statements on the test session during the preview."""
        statements.append(sql.strip().split()[0].upper())

    connection = db_session.connection()
    event.listen(connection, "before_cursor_execute", collect_sql)
    try:
        response = api_client.post(url, json=payload)
    finally:
        event.remove(connection, "before_cursor_execute", collect_sql)
    assert response.status_code == 200
    assert "no-store" in response.headers["cache-control"]
    assert "SELECT" in statements
    assert set(statements) <= {"SELECT", "BEGIN"}
    assert response.json() == {
        "direct": "full",
        "proposed_direct": None,
        "before": "full",
        "after": None,
        "before_source": "direct",
        "after_source": None,
        "effective_changed": True,
        "published": published,
        "outcome": "public_only" if published else "none",
        "source_restricted": False,
        "remaining": [],
    }
    assert api_client.get(f"{resource}/shares").json() == stored
    assert api_client.get(f"{access}/me").json()["source"] == "owner"
    for invalid in (
        {"target_user_id": target},
        {**payload, "proposed_direct": "owner"},
        {**payload, "extra": True},
    ):
        assert api_client.post(url, json=invalid).status_code == 422
    for invisible in (dev_other.profile.id, owner.user.id, uuid4()):
        assert (
            api_client.post(
                url, json={**payload, "target_user_id": str(invisible)}
            ).status_code
            == 404
        )

    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    assert api_client.post(url, json=payload).status_code == 403
    assert api_client.get(f"{access}/me").json()["effective"] == "full"
    overrides[get_current_user_id] = lambda: str(owner.user.id)
    assert api_client.delete(f"{resource}/shares/{target}").status_code == 204
    assert api_client.post(url, json=payload).status_code == 404
    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    assert api_client.get(f"{access}/me").status_code == 403


def test_caller_and_owner_see_the_same_effective_level(
    api_client: TestClient,
    dev_owner_with_question: DeveloperWithQuestion,
    dev_other: DeveloperActor,
) -> None:
    """Keep the direct tie, preview fallback and compare the saved result."""
    owner = dev_owner_with_question
    overrides = api_client.app.dependency_overrides
    overrides[get_current_user_id] = lambda: str(owner.user.id)
    resource = f"/resource-access/{owner.question.id}"
    access = f"/questions/{owner.question.id}/access"
    target = str(dev_other.user.id)
    created = api_client.post("/collections/", json={"title": "Statics"})
    cid = created.json()["id"]
    assert api_client.get(f"/questions/{cid}/access/me").status_code == 404
    assert (
        api_client.post(
            f"/collections/{cid}/questions",
            json={"question_id": str(owner.question.id)},
        ).status_code
        == 201
    )
    assert (
        api_client.post(
            f"/resource-access/{cid}/shares/{target}", json={"level": "full"}
        ).status_code
        == 201
    )
    assert (
        api_client.post(
            f"{resource}/shares/{target}", json={"level": "view"}
        ).status_code
        == 201
    )
    paths = [{"id": cid, "title": "Statics", "level": "edit"}]
    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    mine = api_client.get(f"{access}/me", params={"target_user_id": str(owner.user.id)})
    assert mine.status_code == 200
    assert "no-store" in mine.headers["cache-control"]
    assert mine.json() == {
        "direct": "view",
        "effective": "edit",
        "source": "collection",
        "published": False,
        "paths": paths,
    }
    overrides[get_current_user_id] = lambda: str(owner.user.id)
    url = f"{access}/share-preview"
    removal = {"target_user_id": target, "proposed_direct": None}
    assert api_client.post(url, json=removal).json()["outcome"] == "unchanged"
    assert (
        api_client.post(url, json={**removal, "proposed_direct": "full"}).json()[
            "outcome"
        ]
        == "increased"
    )
    assert (
        api_client.patch(
            f"{resource}/shares/{target}", json={"level": "edit"}
        ).status_code
        == 200
    )
    tie = api_client.post(url, json=removal).json()
    assert tie["before_source"] == "direct"
    assert tie["after_source"] == "collection"
    assert tie["effective_changed"] is False
    assert (
        api_client.patch(
            f"{resource}/shares/{target}", json={"level": "full"}
        ).status_code
        == 200
    )
    downgrade = api_client.post(url, json={**removal, "proposed_direct": "view"}).json()
    assert downgrade["before"] == "full"
    assert downgrade["after"] == "edit"
    assert downgrade["outcome"] == "reduced"
    assert downgrade["remaining"] == paths
    assert api_client.delete(f"{resource}/shares/{target}").status_code == 204
    assert api_client.post(url, json=removal).status_code == 404
    overrides[get_current_user_id] = lambda: str(dev_other.user.id)
    assert api_client.get(f"{access}/me").json() == {**mine.json(), "direct": None}
