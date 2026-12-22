from datetime import UTC, datetime

import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app_test.integration.resources.conftest import (
    MakeManager,
    ResourceTestRecord,
    SampleManager,
    SampleUpdate,
)
from app_test.support.actors import DeveloperActor
from backend.developer.model import DeveloperProfile
from backend.resources import (
    AccessLevel,
    Resource,
    ResourceGrantManager,
    ResourceStatus,
    ResourceType,
)
from backend.resources.exceptions import ResourceAccessDenied


def test_persisted_grants_control_resource_operations(
    manager: SampleManager,
    grants: ResourceGrantManager[DeveloperProfile],
    test_engine: Engine,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    """Stored grants determine which resource operations are permitted."""
    owner, recipient = dev_owner.profile, dev_other.profile

    resource, _ = manager.create(owner, "Initial title")
    resource_id = resource.id

    # Without a grant, the recipient cannot read the resource.
    with pytest.raises(ResourceAccessDenied, match="Requires view access"):
        manager.get(recipient, resource_id)

    # VIEW permits reading but does not permit changing the stored record.
    grants.grant(owner, recipient, resource_id, AccessLevel.VIEW)

    _, record = manager.get(recipient, resource_id)
    assert record.id == resource_id
    assert record.title == "Initial title"

    with pytest.raises(ResourceAccessDenied, match="Requires edit access"):
        manager.update(
            recipient,
            resource_id,
            SampleUpdate(title="Unauthorized change"),
        )

    with Session(test_engine) as verification:
        stored = verification.get(ResourceTestRecord, resource_id)
        assert stored is not None
        assert stored.title == "Initial title"

    # Upgrading the persisted grant permits an update.
    grants.update(owner, recipient, resource_id, AccessLevel.EDIT)
    manager.update(
        recipient,
        resource_id,
        SampleUpdate(title="Revised title"),
    )

    with Session(test_engine) as verification:
        stored = verification.get(ResourceTestRecord, resource_id)
        assert stored is not None
        assert stored.title == "Revised title"

    # Removing the grant removes the recipient's access.
    grants.revoke(owner, recipient, resource_id)

    with pytest.raises(ResourceAccessDenied, match="Requires view access"):
        manager.get(recipient, resource_id)


def test_authorization_sees_ownership_changed_in_another_session(
    manager: SampleManager,
    test_engine: Engine,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    """Authorization uses current ownership despite previously loaded data."""
    original_owner = dev_owner.profile
    new_owner = dev_other.profile

    resource, _ = manager.create(original_owner, "Initial title")
    resource_id = resource.id

    # Load the resource and confirm the original owner has access.
    _, record = manager.get(original_owner, resource_id)
    assert record.id == resource_id

    # Change ownership through a separate database session.
    with Session(test_engine) as writer:
        stored = writer.get(Resource, resource_id)
        assert stored is not None
        stored.owner_id = new_owner.id
        writer.commit()

    # The original session still holds the old ownership value.
    assert resource.owner_id == original_owner.id

    # Authorization must refresh ownership and reject the former owner.
    with pytest.raises(ResourceAccessDenied, match="Requires view access"):
        manager.get(original_owner, resource_id)

    # The new owner gains access without needing a direct grant.
    refreshed, record = manager.get(new_owner, resource_id)
    assert refreshed.owner_id == new_owner.id
    assert record.id == resource_id
    assert record.title == "Initial title"


def test_create_commits_shared_id_and_owner(
    make_manager: MakeManager, dev_owner: DeveloperActor, test_engine: Engine
) -> None:
    resource, record = make_manager(AccessLevel.OWNER).create(
        dev_owner.profile, "Initial title"
    )

    assert resource.id == record.id
    with Session(test_engine) as session:
        stored_resource = session.get(Resource, resource.id)
        stored_record = session.get(ResourceTestRecord, record.id)
        assert stored_resource is not None
        assert stored_resource.owner_id == dev_owner.profile.id
        assert stored_resource.type is ResourceType.QUESTION
        assert stored_record is not None
        assert stored_record.title == "Initial title"


def test_get_uses_view_action(
    make_manager: MakeManager, dev_owner: DeveloperActor, dev_other: DeveloperActor
) -> None:
    resource, _ = make_manager(AccessLevel.OWNER).create(
        dev_owner.profile, payload=None
    )

    with pytest.raises(ResourceAccessDenied, match="Requires view access"):
        make_manager(None).get(dev_other.profile, resource.id)

    _, record = make_manager(AccessLevel.VIEW).get(dev_other.profile, resource.id)
    assert record.title == "Untitled"


def test_update_uses_policy_and_updates_subtype(
    make_manager: MakeManager, dev_owner: DeveloperActor, dev_other: DeveloperActor
) -> None:
    resource, _ = make_manager(AccessLevel.OWNER).create(
        dev_owner.profile, payload=None
    )

    with pytest.raises(ResourceAccessDenied, match="Requires edit access"):
        make_manager(AccessLevel.VIEW).update(
            dev_other.profile,
            resource.id,
            SampleUpdate(title="Denied", status=ResourceStatus.PUBLISHED),
        )

    resource, record = make_manager(AccessLevel.EDIT).update(
        dev_other.profile,
        resource.id,
        SampleUpdate(title="Revised title", status=ResourceStatus.PUBLISHED),
    )
    assert resource.status is ResourceStatus.PUBLISHED
    assert record.title == "Revised title"


def test_failed_update_preserves_resource_and_subtype(
    manager: SampleManager,
    test_engine: Engine,
    dev_owner: DeveloperActor,
) -> None:
    """A failed update leaves shared and subtype data unchanged."""
    owner = dev_owner.profile
    resource, _ = manager.create(owner, "Initial title")
    resource_id = resource.id

    with pytest.raises(IntegrityError, match="CHECK constraint failed"):
        manager.update(
            owner,
            resource_id,
            SampleUpdate(title="", status=ResourceStatus.PUBLISHED),
        )

    with Session(test_engine) as verification:
        stored_resource = verification.get(Resource, resource_id)
        stored_record = verification.get(ResourceTestRecord, resource_id)

        assert stored_resource is not None
        assert stored_resource.status is ResourceStatus.DRAFT
        assert stored_record is not None
        assert stored_record.title == "Initial title"

    # The manager's session is usable after the rollback.
    _, record = manager.get(owner, resource_id)
    assert record.title == "Initial title"


def test_subtype_edit_advances_timestamp_and_preserves_status(
    make_manager: MakeManager, dev_owner: DeveloperActor, db_session: Session
) -> None:
    """A title-only change updates the shared timestamp once."""
    manager = make_manager(AccessLevel.OWNER)
    resource, _ = manager.create(dev_owner.profile, "Initial title")
    resource.status = ResourceStatus.PUBLISHED
    resource.updated_at = datetime(2020, 1, 1, tzinfo=UTC)
    db_session.commit()
    db_session.refresh(resource)
    original = resource.updated_at

    update = SampleUpdate(title="Revised title")
    manager.update(dev_owner.profile, resource.id, update)
    db_session.refresh(resource)
    assert resource.status is ResourceStatus.PUBLISHED
    assert resource.updated_at > original

    revised = resource.updated_at
    manager.update(dev_owner.profile, resource.id, update)
    db_session.refresh(resource)
    assert resource.updated_at == revised


def test_delete_checks_policy_before_cleanup(
    make_manager: MakeManager,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    db_session: Session,
) -> None:
    resource, _ = make_manager(AccessLevel.OWNER).create(
        dev_owner.profile, payload=None
    )
    resource_id = resource.id
    editor = make_manager(AccessLevel.EDIT)

    with pytest.raises(ResourceAccessDenied, match="Requires full access"):
        editor.delete(dev_other.profile, resource_id)

    assert editor.cleaned_id is None
    assert db_session.get(ResourceTestRecord, resource_id) is not None
    manager = make_manager(AccessLevel.FULL)
    manager.delete(dev_other.profile, resource_id)

    assert manager.cleaned_id == resource_id
    assert manager.recovered_id is None
    assert db_session.get(ResourceTestRecord, resource_id) is None
    assert db_session.get(Resource, resource_id) is None


def test_failed_delete_restores_records_and_runs_recovery(
    manager: SampleManager,
    test_engine: Engine,
    dev_owner: DeveloperActor,
) -> None:
    """A database deletion failure restores records and cleanup state."""
    owner = dev_owner.profile
    resource, _ = manager.create(owner, "Initial title")
    resource_id = resource.id

    with test_engine.begin() as connection:
        connection.exec_driver_sql("""
            CREATE TRIGGER block_resource_delete
            BEFORE DELETE ON resource
            BEGIN
                SELECT RAISE(ABORT, 'blocked resource delete');
            END
        """)

    with pytest.raises(IntegrityError, match="blocked resource delete"):
        manager.delete(owner, resource_id)

    assert manager.cleaned_id is None
    assert manager.recovered_id == resource_id

    with Session(test_engine) as verification:
        stored_resource = verification.get(Resource, resource_id)
        stored_record = verification.get(ResourceTestRecord, resource_id)

        assert stored_resource is not None
        assert stored_resource.owner_id == owner.id
        assert stored_record is not None
        assert stored_record.title == "Initial title"

    _, record = manager.get(owner, resource_id)
    assert record.title == "Initial title"


def test_create_rolls_back_resource_when_subtype_insert_fails(
    make_manager: MakeManager, dev_owner: DeveloperActor, db_session: Session
) -> None:
    with pytest.raises(IntegrityError):
        make_manager(AccessLevel.OWNER).create(dev_owner.profile, payload="")

    assert db_session.exec(select(Resource)).all() == []
    assert db_session.exec(select(ResourceTestRecord)).all() == []
