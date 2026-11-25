from abc import ABC, abstractmethod
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol
from uuid import UUID

from sqlmodel import Session

from backend.authorization import AccessLevel
from backend.interfaces.repository import Repository
from backend.resources.authorizer.autorizer import ResourceAuthorizer
from backend.resources.models import Resource, ResourceStatus, ResourceType
from backend.resources.types import Actor
from typing import Generator


class ResourceSubtype(Protocol):
    @property
    def resource_id(self) -> UUID: ...


class ResourceNotFound(LookupError):
    """The requested resource or its subtype could not be loaded."""


class ResourceManager[ActorT: Actor, RecordT: ResourceSubtype, CreateT, UpdateT](ABC):
    def __init__(
        self,
        session: Session,
        resources: Repository[Resource],
        records: Repository[RecordT],
        authorizer: ResourceAuthorizer[ActorT],
        *,
        resource_type: ResourceType,
    ) -> None:
        self._session = session
        self._resources = resources
        self._records = records
        self._authorizer = authorizer
        self._resource_type = resource_type

    def get(self, actor: ActorT, resource_id: UUID) -> tuple[Resource, RecordT]:
        """Load the resource and subtype for an actor with view access."""
        with self._rollback_on_error():
            return self._load(actor, resource_id, AccessLevel.VIEW)

    def create(
        self, actor: ActorT, payload: CreateT | None = None
    ) -> tuple[Resource, RecordT]:
        """Create the shared resource and its subtype in one transaction."""
        with self._rollback_on_error():
            resource = self._resources.add(
                Resource(owner_id=actor.id, type=self._resource_type)
            )
            self._session.flush()

            record = self._build_record(resource.id, payload)
            self._check_resource_id(record, resource.id)
            record = self._records.add(record)

            self._session.commit()
            return resource, record

    def edit(
        self,
        actor: ActorT,
        resource_id: UUID,
        update: UpdateT | None = None,
        *,
        minimum_level: AccessLevel,
        status: ResourceStatus | None = None,
    ) -> tuple[Resource, RecordT]:
        """Apply shared status changes and subtype updates after authorization."""
        with self._rollback_on_error():
            resource, record = self._load(actor, resource_id, minimum_level)

            if status is not None:
                resource.status = status
                self._resources.edit(resource)

            if update is not None:
                self._apply_update(record, update)
                self._check_resource_id(record, resource_id)
                self._records.edit(record)

            self._session.commit()
            return resource, record

    def delete(
        self, actor: ActorT, resource_id: UUID, *, minimum_level: AccessLevel
    ) -> None:
        """Run subtype cleanup and delete both rows after authorization."""
        with self._rollback_on_error():
            resource, record = self._load(actor, resource_id, minimum_level)
            self._cleanup_record(record)
            self._records.delete(record)
            self._session.flush()
            self._resources.delete(resource)
            self._session.commit()

    @abstractmethod
    def _build_record(self, resource_id: UUID, payload: CreateT | None) -> RecordT:
        """Build a subtype record linked to the new resource."""
        raise NotImplementedError

    def _apply_update(self, _record: RecordT, _update: UpdateT) -> None:
        """Apply the update to the loaded subtype record in place."""
        raise NotImplementedError

    @abstractmethod
    def _cleanup_record(self, record: RecordT) -> None:
        """Perform subtype-specific cleanup before deleting its row."""
        raise NotImplementedError

    def _load(
        self, actor: ActorT, resource_id: UUID, minimum_level: AccessLevel
    ) -> tuple[Resource, RecordT]:
        """Validate the resource type and authorize before loading the subtype."""
        resource = self._resources.get(resource_id)
        if resource is None or resource.type != self._resource_type:
            raise ResourceNotFound(str(resource_id))

        self._authorizer.require(actor, resource_id, minimum_level)

        record = self._records.get(resource_id)
        if record is None:
            raise ResourceNotFound(str(resource_id))
        return resource, record

    @staticmethod
    def _check_resource_id(record: RecordT, resource_id: UUID) -> None:
        if record.resource_id != resource_id:
            raise ValueError("Subtype must use the resource ID")

    @contextmanager
    def _rollback_on_error(self) -> Generator[None]:
        try:
            yield
        except Exception:
            self._session.rollback()
            raise


class RecordResourceManager[ActorT: Actor, RecordT: ResourceSubtype](
    ResourceManager[ActorT, RecordT, RecordT, RecordT]
):
    """Use the subtype record as both the create payload and update input."""
