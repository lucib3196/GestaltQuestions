from abc import ABC, abstractmethod
from collections.abc import Generator, Sequence
from contextlib import ExitStack, contextmanager
from typing import Literal
from uuid import UUID

from pydantic import BaseModel
from sqlmodel import Session, col, select

from backend.interfaces.repository import Repository
from backend.resources.authorizer.authorizer import ResourceAuthorizer
from backend.resources.exceptions import ResourceAccessDenied, ResourceNotFound
from backend.resources.models import Resource, ResourceStatus, ResourceType
from backend.resources.types import Actor, ResourceSubtype


class ResourceManager[
    ActorT: Actor,
    RecordT: ResourceSubtype,
    CreateT,
    UpdateT,
    ActionT,
](ABC):
    """Coordinate authorization and persistence for resources and their subtypes."""

    # Public methods

    def __init__(
        self,
        session: Session,
        resources: Repository[Resource, BaseModel],
        records: Repository[RecordT, UpdateT],
        authorizer: ResourceAuthorizer[ActorT, ActionT] | None,
        *,
        resource_type: ResourceType,
    ) -> None:
        """Configure persistence, resource type, and the authorizer."""
        self._session = session
        self._resources = resources
        self._records = records
        self._authorizer = authorizer
        self._resource_type = resource_type

    def get(self, actor: ActorT, resource_id: UUID) -> tuple[Resource, RecordT]:
        """Load the resource and subtype after checking the view action."""
        with self._rollback_on_error():
            return self._load(actor, resource_id, "view")

    def create(self, actor: ActorT, payload: CreateT) -> tuple[Resource, RecordT]:
        """Create the shared resource and its subtype in one transaction."""
        with self._rollback_on_error():
            resource, record = self.stage_create(actor, payload)
            self._session.commit()
            return resource, record

    def edit(
        self,
        actor: ActorT,
        resource_id: UUID,
        update: UpdateT | None = None,
        *,
        status: ResourceStatus | None = None,
    ) -> tuple[Resource, RecordT]:
        """Apply shared status changes and subtype updates after authorization."""
        with self._rollback_on_error():
            resource, record = self._load(actor, resource_id, "edit")
            self.stage_edit(resource, record, update, status=status)
            self._session.commit()
            return resource, record

    def delete(self, actor: ActorT, resource_id: UUID) -> None:
        """Run subtype cleanup and delete both rows after authorization."""
        with ExitStack() as recovery, self._rollback_on_error():
            resource, record = self._load(actor, resource_id, "delete")
            self.stage_delete(resource, record, recovery)
            self._session.commit()
            recovery.pop_all()

    # Stage operations if needed

    def stage_create(
        self, actor: ActorT, payload: CreateT, *, resource_id: UUID | None = None
    ) -> tuple[Resource, RecordT]:
        """Stage the shared resource and subtype in the caller's transaction."""
        resource = Resource(owner_id=actor.id, type=self._resource_type)
        if resource_id is not None:
            resource.id = resource_id
        resource = self._resources.add(resource)
        self._session.flush()

        record = self._build_record(resource.id, payload)
        self._check_resource_id(record, resource.id)
        record = self._records.add(record)

        self._session.flush()
        return resource, record

    def stage_edit(
        self,
        resource: Resource | None,
        record: RecordT,
        update: UpdateT | None,
        *,
        status: ResourceStatus | None,
    ) -> None:
        """Apply resource status and subtype changes in the current transaction."""
        record_id = record.id
        if resource is not None and status is not None:
            resource.status = status
            self._resources.edit(resource)

        if update is not None:
            self._apply_update(record, update)
            self._check_resource_id(record, record_id)

    def stage_delete(
        self, resource: Resource | None, record: RecordT, recovery: ExitStack
    ) -> None:
        """Stage subtype cleanup and deletion of the database rows."""
        self._cleanup_record(record, recovery)
        self._records.delete(record)
        self._session.flush()
        if resource is not None:
            self._resources.delete(resource)

    def list_owned_resource(
        self,
        actor: ActorT,
        *,
        offset: int | None = None,
        limit: int | None = None,
    ) -> Sequence[RecordT]:
        """Return a page of subtype records owned by the actor."""
        model = self._records.model
        stmt = (
            select(model)
            .join(Resource, col(Resource.id) == col(model.id))
            .where(
                col(Resource.owner_id) == actor.id,
                col(Resource.type) == self._resource_type,
            )
            .order_by(col(Resource.id))
            .offset(offset)
            .limit(limit)
        )
        return self._session.exec(stmt).all()

    # Abstract methods

    @abstractmethod
    def _build_record(self, resource_id: UUID, payload: CreateT) -> RecordT:
        """Build a subtype record linked to the new resource."""
        raise NotImplementedError

    @abstractmethod
    def _apply_update(self, record: RecordT, update: UpdateT) -> None:
        """Apply the update to the loaded subtype record in place."""
        raise NotImplementedError

    @abstractmethod
    def _cleanup_record(self, record: RecordT, recovery: ExitStack) -> None:
        """Perform subtype-specific cleanup before deleting its row."""
        raise NotImplementedError

    # Private helpers

    def _load(
        self,
        actor: ActorT,
        resource_id: UUID,
        operation: Literal["view", "edit", "delete"] | None = None,
        *,
        action: ActionT | None = None,
    ) -> tuple[Resource, RecordT]:
        """Authorize the operation or action before loading the subtype."""
        resource = self._require_resource(resource_id)
        authorizer = self._require_authorizer(resource_id)

        if operation is not None and action is None:
            authorizer.require_operation(actor, resource_id, operation)
        elif action is not None and operation is None:
            authorizer.require_action(actor, resource_id, action)
        else:
            raise ValueError("Pass exactly one resource operation or action")

        return resource, self._require_record(resource_id)

    def _require_resource(self, resource_id: UUID) -> Resource:
        """Load a resource of the expected type or raise if absent."""
        resource = self._find_resource(resource_id)
        if resource is None:
            raise ResourceNotFound(str(resource_id))
        return resource

    def _require_authorizer(
        self, resource_id: UUID
    ) -> ResourceAuthorizer[ActorT, ActionT]:
        """Return the configured authorizer or deny the operation."""
        if self._authorizer is None:
            raise ResourceAccessDenied(
                reason="No resource authorizer configured", resource_id=str(resource_id)
            )
        return self._authorizer

    def _require_record(self, resource_id: UUID) -> RecordT:
        """Load the subtype record or raise if absent."""
        record = self._records.get(resource_id)
        if record is None:
            raise ResourceNotFound(str(resource_id))
        return record

    def _find_resource(self, resource_id: UUID) -> Resource | None:
        """Find a resource of the type handled by this manager."""
        resource = self._resources.get(resource_id)
        if resource is not None and resource.type == self._resource_type:
            return resource
        return None

    @contextmanager
    def _rollback_on_error(self) -> Generator[None]:
        """Roll back the current transaction if an operation raises."""
        try:
            yield
        except Exception:
            self._session.rollback()
            raise

    # Static methods

    @staticmethod
    def _check_resource_id(record: RecordT, resource_id: UUID) -> None:
        """Ensure the subtype record uses the shared resource ID."""
        if record.id != resource_id:
            raise ValueError("Subtype must use the resource ID")


class RecordResourceManager[ActorT: Actor, RecordT: ResourceSubtype, ActionT](
    ResourceManager[ActorT, RecordT, RecordT, RecordT, ActionT]
):
    """Use the subtype record as both the create payload and update input."""
