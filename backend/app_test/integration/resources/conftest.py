from collections.abc import Callable, Sequence
from contextlib import ExitStack
from typing import ClassVar, override
from uuid import UUID

import pytest
from pydantic import BaseModel
from sqlalchemy import CheckConstraint, Column, ForeignKey, MetaData, Uuid
from sqlalchemy.engine import Engine
from sqlmodel import Field, Session, SQLModel

from app_test.support.authorizers import make_resource_authorizer
from backend.developer.model import DeveloperProfile
from backend.repository import SQLModelRepository
from backend.resources import (
    AccessLevel,
    CustomResourceAction,
    DirectAccessProvider,
    Resource,
    ResourceAccessPolicy,
    ResourceAuthorizer,
    ResourceGrantManager,
    ResourceManager,
    ResourceStatus,
    ResourceType,
)
from backend.resources.repository import ResourceAccessRepository, ResourceRepository


class ResourceTestRecord(SQLModel, table=True):
    __tablename__ = "test_resource_record"  # type: ignore
    metadata: ClassVar[MetaData] = MetaData()  # type: ignore
    __table_args__ = (CheckConstraint("title <> ''"),)

    id: UUID = Field(
        sa_column=Column(Uuid, ForeignKey(Resource.__table__.c.id), primary_key=True)  # type: ignore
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
    recovered_id: UUID | None = None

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
        """Register recovery before recording cleanup."""
        recovery.callback(self._recover_delete, record.id)
        self.cleaned_id = record.id
        return ()

    def _recover_delete(self, resource_id: UUID) -> None:
        """Undo cleanup and record that recovery ran."""
        self.cleaned_id = None
        self.recovered_id = resource_id


type MakeManager = Callable[[AccessLevel | None], SampleManager]


@pytest.fixture
def sample_session(
    db_session: Session,
    test_engine: Engine,
) -> Session:
    """Create the sample table and reuse the test's database session."""
    ResourceTestRecord.__table__.create(test_engine)  # type: ignore
    return db_session


@pytest.fixture
def manager(sample_session: Session) -> SampleManager:
    """Provide a manager backed by real ownership and grants."""
    resources = ResourceRepository(sample_session)
    access = ResourceAccessRepository(sample_session)

    provider = DirectAccessProvider(
        resources,
        access,
        resource_type=ResourceType.QUESTION,
    )
    return SampleManager(
        session=sample_session,
        resources=resources,
        records=SQLModelRepository(sample_session, ResourceTestRecord),
        authorizer=ResourceAuthorizer(provider, SAMPLE_POLICY),
        resource_type=ResourceType.QUESTION,
    )


@pytest.fixture
def grants(
    sample_session: Session,
) -> ResourceGrantManager[DeveloperProfile]:
    """Provide persisted direct-grant operations."""
    return ResourceGrantManager(
        sample_session,
        ResourceAccessRepository(sample_session),
    )


@pytest.fixture
def make_manager(sample_session: Session) -> MakeManager:
    """Build managers with a chosen access level."""

    def make(level: AccessLevel | None) -> SampleManager:
        return SampleManager(
            session=sample_session,
            resources=ResourceRepository(sample_session),
            records=SQLModelRepository(sample_session, ResourceTestRecord),
            authorizer=make_resource_authorizer(level, SAMPLE_POLICY),
            resource_type=ResourceType.QUESTION,
        )

    return make
