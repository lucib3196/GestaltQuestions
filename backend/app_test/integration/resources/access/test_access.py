from __future__ import annotations

from collections.abc import Callable
from uuid import uuid4

import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from app_test.factories.developer_factory import MakeDeveloperProfile
from app_test.factories.user_factory import MakeUser
from app_test.support.actors import DeveloperActor
from backend.developer.model import DeveloperProfile
from backend.resources import AccessLevel, Resource, ResourceGrantManager, ResourceType
from backend.resources.exceptions import (
    ResourceAccessDenied,
    ResourceAccessValidationError,
)
from backend.resources.repository import ResourceAccessRepository

type MakeResource = Callable[[DeveloperProfile, ResourceType], Resource]


@pytest.fixture
def access(db_session: Session) -> ResourceGrantManager[DeveloperProfile]:
    return ResourceGrantManager(db_session, ResourceAccessRepository(db_session))


@pytest.fixture
def make_resource(
    db_session: Session,
) -> Callable[[DeveloperProfile, ResourceType], Resource]:
    def make(owner: DeveloperProfile, kind: ResourceType) -> Resource:
        resource = Resource(owner_id=owner.id, type=kind)
        db_session.add(resource)
        db_session.commit()
        return resource

    return make


def test_share_again_preserves_grant_id_and_allows_revocation(
    access: ResourceGrantManager[DeveloperProfile],
    make_resource: MakeResource,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    owner, recipient = dev_owner.profile, dev_other.profile
    resource_id = make_resource(owner, ResourceType.QUESTION).id
    original_id = access.upsert(owner, recipient, resource_id, AccessLevel.VIEW).id

    updated = access.upsert(owner, recipient, resource_id, AccessLevel.EDIT)
    assert updated.id == original_id
    assert updated.granted_by_id == owner.id
    assert updated.access_level is AccessLevel.EDIT
    assert (
        access.update(owner, recipient, resource_id, AccessLevel.FULL).id == original_id
    )

    assert access.revoke_if_present(owner, recipient, resource_id)
    assert access.get(recipient, resource_id) is None
    assert not access.revoke_if_present(owner, recipient, resource_id)


def test_non_owner_cannot_share(
    access: ResourceGrantManager[DeveloperProfile],
    make_resource: MakeResource,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    resource_id = make_resource(dev_owner.profile, ResourceType.COLLECTION).id

    with pytest.raises(ResourceAccessDenied, match="Only the owner"):
        access.upsert(
            dev_other.profile, dev_other.profile, resource_id, AccessLevel.VIEW
        )

    assert access.get(dev_other.profile, resource_id) is None


def test_owner_level_cannot_be_granted(
    access: ResourceGrantManager[DeveloperProfile],
    make_resource: MakeResource,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    resource_id = make_resource(dev_owner.profile, ResourceType.QUESTION).id

    with pytest.raises(ResourceAccessValidationError, match="Ownership comes from"):
        access.upsert(
            dev_owner.profile, dev_other.profile, resource_id, AccessLevel.OWNER
        )

    assert access.get(dev_other.profile, resource_id) is None


def test_batch_share_upserts_each_unique_pair(
    access: ResourceGrantManager[DeveloperProfile],
    make_resource: MakeResource,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_user: MakeUser,
    make_developer_profile: MakeDeveloperProfile,
) -> None:
    owner, bob = dev_owner.profile, dev_other.profile
    carol = make_developer_profile(make_user())
    question_id = make_resource(owner, ResourceType.QUESTION).id
    collection_id = make_resource(owner, ResourceType.COLLECTION).id
    original_id = access.upsert(owner, bob, question_id, AccessLevel.VIEW).id

    grants = access.upsert_for_resources(
        owner,
        [bob, carol, bob],
        [question_id, collection_id, collection_id],
        AccessLevel.EDIT,
    )

    assert len(grants) == 4
    assert {(grant.resource_id, grant.granted_to_id) for grant in grants} == {
        (question_id, bob.id),
        (question_id, carol.id),
        (collection_id, bob.id),
        (collection_id, carol.id),
    }
    assert all(grant.access_level is AccessLevel.EDIT for grant in grants)
    stored = access.get(bob, question_id)
    assert stored is not None
    assert stored.id == original_id


def test_duplicate_invitation_rolls_back_new_grants(
    access: ResourceGrantManager[DeveloperProfile],
    make_resource: MakeResource,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    """Roll back the whole batch if a later resource already has a grant."""
    owner, recipient = dev_owner.profile, dev_other.profile
    question_id = make_resource(owner, ResourceType.QUESTION).id
    collection_id = make_resource(owner, ResourceType.COLLECTION).id
    original = access.grant(owner, recipient, collection_id, AccessLevel.EDIT)
    original_id = original.id

    with pytest.raises(ResourceAccessValidationError, match="Access already exists"):
        access.grant_for_resources(
            owner, [recipient], [question_id, collection_id], AccessLevel.VIEW
        )

    assert access.get(recipient, question_id) is None
    stored = access.get(recipient, collection_id)
    assert stored is not None
    assert stored.id == original_id
    assert stored.access_level is AccessLevel.EDIT


def test_batch_share_rolls_back_inserts_and_updates_on_commit_failure(
    access: ResourceGrantManager[DeveloperProfile],
    test_engine: Engine,
    make_resource: MakeResource,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_user: MakeUser,
    make_developer_profile: MakeDeveloperProfile,
) -> None:
    owner, bob = dev_owner.profile, dev_other.profile
    carol = make_developer_profile(make_user())
    question_id = make_resource(owner, ResourceType.QUESTION).id
    collection_id = make_resource(owner, ResourceType.COLLECTION).id
    access.upsert(owner, bob, question_id, AccessLevel.VIEW)
    missing_profile = DeveloperProfile(user_id=uuid4())

    with test_engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        connection.commit()
        with Session(connection) as session:
            manager = ResourceGrantManager(session, ResourceAccessRepository(session))
            with pytest.raises(IntegrityError, match="FOREIGN KEY constraint failed"):
                manager.upsert_for_resources(
                    owner,
                    [bob, carol, missing_profile],
                    [question_id, collection_id],
                    AccessLevel.EDIT,
                )

            original = manager.get(bob, question_id)
            assert original is not None
            assert original.access_level is AccessLevel.VIEW
            assert manager.get(bob, collection_id) is None
            assert manager.get(carol, question_id) is None
            assert manager.get(carol, collection_id) is None
