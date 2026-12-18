from collections.abc import Callable, Sequence
from contextlib import ExitStack
from datetime import UTC, datetime
from typing import ClassVar, override
from uuid import UUID

import pytest
from pydantic import BaseModel
from sqlalchemy import CheckConstraint, Column, ForeignKey, MetaData, Uuid
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlmodel import Field, Session, SQLModel, select

from app_test.support.actors import DeveloperActor
from app_test.support.authorizers import make_resource_authorizer
from backend.developer.model import DeveloperProfile
from backend.repository import SQLModelRepository
from backend.resources import (
    AccessLevel,
    CustomResourceAction,
    Resource,
    ResourceAccessPolicy,
    ResourceManager,
    ResourceStatus,
    ResourceType,
)
from backend.resources.exceptions import ResourceAccessDenied
from backend.resources.repository import ResourceRepository


class ResourceTestRecord(SQLModel, table=True):
    __tablename__ = "test_resource_record"
    metadata: ClassVar[MetaData] = MetaData()
    __table_args__ = (CheckConstraint("title <> ''"),)

    id: UUID = Field(
        sa_column=Column(Uuid, ForeignKey(Resource.__table__.c.id), primary_key=True)
    )
    title: str


class SampleAction(CustomResourceAction):
    """Define the fixture's custom actions."""


SAMPLE_POLICY = ResourceAccessPolicy[SampleAction](action_type=SampleAction, actions={})


class SampleUpdate(BaseModel):
    """Exercise updates to both the shared and subtype records."""

    title: str
    status: ResourceStatus | None = None


class SampleManager(
    ResourceManager[
        DeveloperProfile, ResourceTestRecord, str | None, SampleUpdate, SampleAction
    ]
):
    """Exercise subtype hooks without managing shared rows."""

    cleaned_id: UUID | None = None

    @override
    def _build_record(
        self, actor: DeveloperProfile, resource_id: UUID, payload: str | None
    ) -> ResourceTestRecord:
        """Build the test record with the assigned resource ID."""
        title = "Untitled" if payload is None else payload
        return ResourceTestRecord(id=resource_id, title=title)

    @override
    def _update_record(self, record: ResourceTestRecord, payload: SampleUpdate) -> None:
        """Apply only the subtype title."""
        record.title = payload.title

    @override
    def _prepare_delete(
        self, resource: Resource, record: ResourceTestRecord, recovery: ExitStack
    ) -> Sequence[Resource]:
        """Record cleanup while leaving both deletions to the manager."""
        self.cleaned_id = record.id
        return ()


type MakeManager = Callable[[AccessLevel | None], SampleManager]


@pytest.fixture
def make_manager(
    db_session: Session,
    test_engine: Engine,
) -> MakeManager:
    ResourceTestRecord.__table__.create(test_engine)

    def make(level: AccessLevel | None) -> SampleManager:
        return SampleManager(
            session=db_session,
            resources=ResourceRepository(db_session),
            records=SQLModelRepository(db_session, ResourceTestRecord),
            authorizer=make_resource_authorizer(level, SAMPLE_POLICY),
            resource_type=ResourceType.QUESTION,
        )

    return make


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
    assert db_session.get(ResourceTestRecord, resource_id) is None
    assert db_session.get(Resource, resource_id) is None


def test_create_rolls_back_resource_when_subtype_insert_fails(
    make_manager: MakeManager, dev_owner: DeveloperActor, db_session: Session
) -> None:
    with pytest.raises(IntegrityError):
        make_manager(AccessLevel.OWNER).create(dev_owner.profile, payload="")

    assert db_session.exec(select(Resource)).all() == []
    assert db_session.exec(select(ResourceTestRecord)).all() == []
