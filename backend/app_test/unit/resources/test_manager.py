from collections.abc import Callable
from contextlib import ExitStack
from typing import ClassVar
from uuid import UUID

import pytest
from sqlalchemy import CheckConstraint, Column, ForeignKey, MetaData, Uuid
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlmodel import Field, Session, SQLModel, select

from app_test.support.developer import DeveloperActor
from backend.developer.model import DeveloperProfile
from backend.developer.questions.actions import (
    DeveloperQuestionAction,
    DeveloperQuestionPolicy,
)
from backend.repository import SQLModelRepository
from backend.resources.authorizer.authorizer import ResourceAuthorizer
from backend.resources.exceptions import ResourceAccessDenied
from backend.resources.manager.manager import ResourceManager
from backend.resources.models import AccessLevel, Resource, ResourceStatus, ResourceType
from backend.resources.repository.repositories import ResourceRepository


class ResourceTestRecord(SQLModel, table=True):
    __tablename__ = "test_resource_record"
    metadata: ClassVar[MetaData] = MetaData()
    __table_args__ = (CheckConstraint("title <> ''"),)

    id: UUID = Field(
        sa_column=Column(Uuid, ForeignKey(Resource.__table__.c.id), primary_key=True)
    )
    title: str


class SampleManager(
    ResourceManager[
        DeveloperProfile, ResourceTestRecord, str | None, str, DeveloperQuestionAction
    ]
):
    cleaned_id: UUID | None = None

    def _build_record(
        self, resource_id: UUID, payload: str | None
    ) -> ResourceTestRecord:
        title = "Untitled" if payload is None else payload
        return ResourceTestRecord(id=resource_id, title=title)

    def _apply_update(self, record: ResourceTestRecord, update: str) -> None:
        record.title = update

    def _cleanup_record(self, record: ResourceTestRecord, _recovery: ExitStack) -> None:
        self.cleaned_id = record.id


type MakeManager = Callable[[AccessLevel | None], SampleManager]


@pytest.fixture
def make_manager(
    db_session: Session,
    test_engine: Engine,
    make_resource_authorizer: Callable[
        [AccessLevel | None], ResourceAuthorizer[DeveloperProfile]
    ],
) -> MakeManager:
    ResourceTestRecord.__table__.create(test_engine)

    def make(level: AccessLevel | None) -> SampleManager:
        return SampleManager(
            session=db_session,
            resources=ResourceRepository(db_session),
            records=SQLModelRepository(db_session, ResourceTestRecord),
            authorizer=make_resource_authorizer(level),
            resource_type=ResourceType.QUESTION,
            policy=DeveloperQuestionPolicy(),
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


def test_edit_uses_policy_and_updates_subtype(
    make_manager: MakeManager, dev_owner: DeveloperActor, dev_other: DeveloperActor
) -> None:
    resource, _ = make_manager(AccessLevel.OWNER).create(
        dev_owner.profile, payload=None
    )

    with pytest.raises(ResourceAccessDenied, match="Requires edit access"):
        make_manager(AccessLevel.VIEW).edit(dev_other.profile, resource.id, "Denied")

    resource, record = make_manager(AccessLevel.EDIT).edit(
        dev_other.profile, resource.id, "Revised title", status=ResourceStatus.PUBLISHED
    )
    assert resource.status is ResourceStatus.PUBLISHED
    assert record.title == "Revised title"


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
