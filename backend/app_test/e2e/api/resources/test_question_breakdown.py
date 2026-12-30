"""Exercise owner-only question access explanations."""

from uuid import uuid4

from fastapi.testclient import TestClient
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
    base = f"/resource-access/{owner.question.id}"
    path = f"{base}/breakdown"
    empty = api_client.get(path)
    assert empty.status_code == 200
    assert "no-store" in empty.headers["cache-control"]
    assert empty.json() == {
        "owner_user_id": str(owner.user.id),
        "published": False,
        "direct_count": 0,
        "people": [],
    }
    assert api_client.get(f"/resource-access/{uuid4()}/breakdown").status_code == 404
    recipient = f"/shares/{dev_other.user.id}"
    for title, level in [("Statics", "full"), ("Dynamics", "view")]:
        created = api_client.post("/collections/", json={"title": title})
        assert created.status_code == 201
        cid = created.json()["id"]
        assert api_client.get(f"/resource-access/{cid}/breakdown").status_code == 404
        link = api_client.post(
            f"/collections/{cid}/questions",
            json={"question_id": str(owner.question.id)},
        )
        assert link.status_code == 201
        grant = api_client.post(
            f"/resource-access/{cid}{recipient}", json={"level": level}
        )
        assert grant.status_code == 201

    assert api_client.post(base + recipient, json={"level": "view"}).status_code == 201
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
    assert api_client.patch(base + recipient, json={"level": "edit"}).status_code == 200
    assert api_client.get(path).json()["people"][0]["source"] == "direct"
    assert api_client.delete(base + recipient).status_code == 204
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
    base = f"/resource-access/{owner.question.id}"
    path = f"{base}/breakdown"
    assert api_client.get(path).json()["people"] == []

    recipient = f"{base}/shares/{dev_other.user.id}"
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
    assert api_client.delete(recipient).status_code == 204
    assert api_client.get(path).json()["people"] == []
