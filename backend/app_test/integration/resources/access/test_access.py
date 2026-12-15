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
from backend.resources.access.access import AccessManager
from backend.resources.exceptions import (
    ResourceAccessDenied,
    ResourceAccessValidationError,
)
from backend.resources.models import AccessLevel, Resource, ResourceType
from backend.resources.repository.repositories import ResourceAccessRepository

type MakeResource = Callable[[DeveloperProfile, ResourceType], Resource]


@pytest.fixture
def access(db_session: Session) -> AccessManager[DeveloperProfile]:
    return AccessManager(db_session, ResourceAccessRepository(db_session))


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
    access: AccessManager[DeveloperProfile],
    make_resource: MakeResource,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    owner, recipient = dev_owner.profile, dev_other.profile
    resource_id = make_resource(owner, ResourceType.QUESTION).id
    original_id = access.create(owner, recipient, resource_id, AccessLevel.VIEW).id

    updated = access.create(owner, recipient, resource_id, AccessLevel.EDIT)
    assert updated.id == original_id
    assert updated.granted_by_id == owner.id
    assert updated.access_level is AccessLevel.EDIT
    assert (
        access.update(owner, recipient, resource_id, AccessLevel.FULL).id == original_id
    )

    assert access.delete(owner, recipient, resource_id)
    assert access.get(recipient, resource_id) is None
    assert not access.delete(owner, recipient, resource_id)


def test_non_owner_cannot_share(
    access: AccessManager[DeveloperProfile],
    make_resource: MakeResource,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    resource_id = make_resource(dev_owner.profile, ResourceType.COLLECTION).id

    with pytest.raises(ResourceAccessDenied, match="Only the owner"):
        access.create(
            dev_other.profile, dev_other.profile, resource_id, AccessLevel.VIEW
        )

    assert access.get(dev_other.profile, resource_id) is None


def test_owner_level_cannot_be_granted(
    access: AccessManager[DeveloperProfile],
    make_resource: MakeResource,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    resource_id = make_resource(dev_owner.profile, ResourceType.QUESTION).id

    with pytest.raises(ResourceAccessValidationError, match="Ownership comes from"):
        access.create(
            dev_owner.profile, dev_other.profile, resource_id, AccessLevel.OWNER
        )

    assert access.get(dev_other.profile, resource_id) is None


def test_batch_share_upserts_each_unique_pair(
    access: AccessManager[DeveloperProfile],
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
    original_id = access.create(owner, bob, question_id, AccessLevel.VIEW).id

    grants = access.batch_share_resources(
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


def test_batch_share_rolls_back_inserts_and_updates_on_commit_failure(
    access: AccessManager[DeveloperProfile],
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
    access.create(owner, bob, question_id, AccessLevel.VIEW)
    missing_profile = DeveloperProfile(user_id=uuid4())

    with test_engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        connection.commit()
        with Session(connection) as session:
            manager = AccessManager(session, ResourceAccessRepository(session))
            with pytest.raises(IntegrityError, match="FOREIGN KEY constraint failed"):
                manager.batch_share_resources(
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
