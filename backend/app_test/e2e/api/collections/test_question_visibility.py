"""Exercise visibility changes through collection and bookmark responses."""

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
from backend.resources import AccessLevel, Resource, ResourceAccess, ResourceStatus


def test_unpublishing_hides_linked_question_without_deleting_bookmarks(
    api_client: TestClient,
    db_session: Session,
    dev_owner: DeveloperActor,
    student_user: User,
    make_table_question: MakeTableQuestion,
    make_table_collection: MakeTableCollection,
) -> None:
    """A reader without a profile loses publication-derived visibility immediately."""
    owner_id = dev_owner.profile.id
    question = make_table_question(owner_id, status=ResourceStatus.PUBLISHED)
    archived = make_table_question(owner_id, status=ResourceStatus.ARCHIVED)
    collection = make_table_collection(
        owner_id, question, archived, status=ResourceStatus.PUBLISHED
    )
    api_client.app.dependency_overrides[get_current_user_id] = lambda: str(
        student_user.id
    )
    detail = f"/collections/{collection.id}"
    bookmark = f"/questions/{question.id}/bookmark"
    assert api_client.put(f"{detail}/bookmark").status_code == 200
    assert api_client.put(bookmark).status_code == 200

    def assert_visible_ids(expected: list[str]) -> None:
        """Check every listing with the same reader and persisted memberships."""
        assert api_client.get(detail).json()["question_ids"] == expected
        for path in ("/collections/public/search", "/collections/bookmarks"):
            assert api_client.get(path).json()[0]["question_ids"] == expected
        rows = api_client.post(
            "/questions/tables/collections/search",
            json={"collection_id": str(collection.id)},
        )
        assert [row["question_id"] for row in rows.json()] == expected
        assert api_client.get("/questions/bookmarks").json() == expected

    def set_status(status: ResourceStatus) -> None:
        """Commit the owner's change independently of the reader's session."""
        with Session(db_session.get_bind()) as writer:
            resource = writer.get(Resource, question.id)
            assert resource is not None
            resource.status = status
            writer.commit()

    assert_visible_ids([str(question.id)])
    set_status(ResourceStatus.DRAFT)
    assert_visible_ids([])
    assert api_client.put(bookmark).status_code == 404

    set_status(ResourceStatus.PUBLISHED)
    assert_visible_ids([str(question.id)])


def test_collection_owner_sees_foreign_draft_only_while_granted_access(
    api_client: TestClient,
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_table_question: MakeTableQuestion,
    make_table_collection: MakeTableCollection,
) -> None:
    """Collection ownership and personal bookmarks cannot replace a revoked grant."""
    draft = make_table_question(dev_other.profile.id)
    collection = make_table_collection(
        dev_owner.profile.id, draft, status=ResourceStatus.PUBLISHED
    )
    grant = ResourceAccess(
        resource_id=draft.id,
        granted_by_id=dev_other.profile.id,
        granted_to_id=dev_owner.profile.id,
        access_level=AccessLevel.VIEW,
    )
    db_session.add(grant)
    db_session.commit()
    api_client.app.dependency_overrides[get_current_user_id] = lambda: str(
        dev_owner.user.id
    )
    bookmark = f"/questions/{draft.id}/bookmark"
    assert api_client.put(bookmark).status_code == 200
    assert api_client.put(f"/collections/{collection.id}/bookmark").status_code == 200
    paths = ("/collections/", "/collections/public/search", "/collections/bookmarks")
    for path in paths:
        assert api_client.get(path).json()[0]["question_ids"] == [str(draft.id)]
    assert api_client.get("/questions/bookmarks").json() == [str(draft.id)]

    db_session.delete(grant)
    db_session.commit()
    for path in paths:
        assert api_client.get(path).json()[0]["question_ids"] == []
    assert api_client.get("/questions/bookmarks").json() == []
    assert api_client.delete(bookmark).status_code == 200
