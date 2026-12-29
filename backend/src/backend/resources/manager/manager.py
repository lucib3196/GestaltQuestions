from abc import ABC, abstractmethod
from collections.abc import Generator, Sequence
from contextlib import ExitStack, contextmanager
from typing import final
from uuid import UUID

from pydantic import BaseModel
from sqlmodel import Session, col, select

from backend.interfaces.repository import Repository
from backend.resources.access.authorizer import ResourceAuthorizer
from backend.resources.access.policy import CustomResourceAction, ResourceAction
from backend.resources.exceptions import ResourceNotFound
from backend.resources.models import Resource, ResourceStatus, ResourceType, utc_now
from backend.resources.types import Actor, ResourceSubtype, ResourceUpdate


class ResourceManager[
    ActorT: Actor,
    RecordT: ResourceSubtype,
    CreateT,
    UpdateT: ResourceUpdate,
    ActionT: CustomResourceAction,
](ABC):
    """Manage the authorized lifecycle of a resource and its subtype.

    Coordinates resource ownership, authorization, persistence, and
    transaction recovery.

    Subclasses define how their records are constructed and updated.
    They may extend deletion when additional cleanup is required.
    """

    def __init__(
        self,
        session: Session,
        resources: Repository[Resource, BaseModel],
        records: Repository[RecordT, UpdateT],
        authorizer: ResourceAuthorizer[ActorT, ActionT],
        *,
        resource_type: ResourceType,
    ) -> None:
        """Configure the repositories, authorizer, and managed resource type."""
        self._session = session
        self._resources = resources
        self._records = records
        self._authorizer = authorizer
        self._resource_type = resource_type

    # -------------------------------------------------------------------------
    # Public operations
    # -------------------------------------------------------------------------

    @final
    def get(
        self,
        actor: ActorT,
        resource_id: UUID,
    ) -> tuple[Resource, RecordT]:
        """Retrieve a resource and its subtype after authorizing the read."""
        with self._rollback_on_error():
            return self._load_authorized(
                actor,
                resource_id,
                ResourceAction.VIEW,
            )

    @final
    def create(
        self,
        actor: ActorT,
        payload: CreateT,
    ) -> tuple[Resource, RecordT]:
        """Create a resource and its subtype in a single transaction."""
        with self._rollback_on_error():
            resource, record = self._create_records(actor, payload)

            self._session.commit()

            return resource, record

    @final
    def update(
        self,
        actor: ActorT,
        resource_id: UUID,
        payload: UpdateT,
    ) -> tuple[Resource, RecordT]:
        """Update a resource and its subtype in a single transaction."""
        with self._rollback_on_error():
            resource, record = self._load_authorized(
                actor,
                resource_id,
                ResourceAction.UPDATE,
            )
            self._update_record(record, payload)
            self._check_resource_id(record, resource_id)

            if payload.status is not None:
                resource.status = ResourceStatus(payload.status)

            if self._session.is_modified(record):
                resource.updated_at = utc_now()

            self._session.commit()

            return resource, record

    @final
    def delete(
        self,
        actor: ActorT,
        resource_id: UUID,
    ) -> None:
        """Delete an authorized resource and its associated subtype."""
        with ExitStack() as recovery, self._rollback_on_error():
            resource, record = self._load_authorized(
                actor,
                resource_id,
                ResourceAction.DELETE,
            )

            additional_resources = self._prepare_delete(resource, record, recovery)

            self._records.delete(record)
            self._session.flush()

            self._resources.delete(resource)
            for additional_resource in additional_resources:
                self._resources.delete(additional_resource)

            self._session.commit()
            recovery.pop_all()

    @final
    def list_owned(
        self,
        actor: ActorT,
        *,
        offset: int | None = None,
        limit: int | None = None,
    ) -> Sequence[RecordT]:
        """Return a page of subtype records owned by the actor."""
        model = self._records.model

        statement = (
            select(model)
            .join(Resource, col(Resource.id) == col(model.id))  # type: ignore
            .where(
                col(Resource.owner_id) == actor.id,
                col(Resource.type) == self._resource_type,
            )
            .order_by(col(Resource.id))
            .offset(offset)
            .limit(limit)
        )

        with self._rollback_on_error():
            return self._session.exec(statement).all()

    # -------------------------------------------------------------------------
    # Subtype operations
    # -------------------------------------------------------------------------

    @abstractmethod
    def _build_record(
        self,
        actor: ActorT,
        resource_id: UUID,
        payload: CreateT,
    ) -> RecordT:
        """Construct a subtype record using the assigned resource ID."""
        raise NotImplementedError

    @abstractmethod
    def _update_record(
        self,
        record: RecordT,
        payload: UpdateT,
    ) -> None:
        """Apply subtype-specific changes to the loaded record."""
        raise NotImplementedError

    def _prepare_delete(
        self,
        resource: Resource,  # noqa: ARG002
        record: RecordT,  # noqa: ARG002
        recovery: ExitStack,  # noqa: ARG002
    ) -> Sequence[Resource]:
        """Prepare cleanup and return additional resources to delete.

        Validate any additional resources and register recovery callbacks
        for reversible external changes. The manager deletes the primary pair.
        """
        return ()

    # -------------------------------------------------------------------------
    # Lifecycle helpers
    # -------------------------------------------------------------------------

    @final
    def _create_records(
        self,
        actor: ActorT,
        payload: CreateT,
        *,
        resource_id: UUID | None = None,
    ) -> tuple[Resource, RecordT]:
        """Create both records within the caller's transaction."""
        resource = Resource(
            owner_id=actor.id,
            type=self._resource_type,
        )

        if resource_id is not None:
            resource.id = resource_id

        resource = self._resources.add(resource)
        self._session.flush()

        record = self._build_record(actor, resource.id, payload)
        self._check_resource_id(record, resource.id)

        record = self._records.add(record)
        self._session.flush()

        return resource, record

    @final
    def _load_authorized(
        self,
        actor: ActorT,
        resource_id: UUID,
        action: ResourceAction | ActionT,
    ) -> tuple[Resource, RecordT]:
        """Authorize an operation and load the associated records."""
        resource = self._require_resource(resource_id)

        self._authorizer.require(actor, resource.id, action)

        record = self._require_record(resource.id)

        return resource, record

    @contextmanager
    def _rollback_on_error(self) -> Generator[None]:
        """Roll back the current transaction when an operation fails."""
        try:
            yield
        except Exception:
            self._session.rollback()
            raise

    # -------------------------------------------------------------------------
    # Resource retrieval
    # -------------------------------------------------------------------------

    def _get_resource(
        self,
        resource_id: UUID,
    ) -> Resource | None:
        """Find a resource belonging to the managed resource type."""
        resource = self._resources.get(resource_id)

        if resource is None or resource.type != self._resource_type:
            return None

        return resource

    def _require_resource(
        self,
        resource_id: UUID,
    ) -> Resource:
        """Retrieve the expected resource or raise if it is unavailable."""
        resource = self._get_resource(resource_id)

        if resource is None:
            raise ResourceNotFound(str(resource_id))

        return resource

    def _require_record(
        self,
        resource_id: UUID,
    ) -> RecordT:
        """Retrieve the associated subtype or raise if it is unavailable."""
        record = self._records.get(resource_id)

        if record is None:
            raise ResourceNotFound(str(resource_id))

        return record

    # -------------------------------------------------------------------------
    # Validation
    # -------------------------------------------------------------------------

    @staticmethod
    def _check_resource_id(
        record: RecordT,
        resource_id: UUID,
    ) -> None:
        """Ensure the subtype retains its assigned resource ID."""
        if record.id != resource_id:
            raise ValueError("Subtype must use the resource ID")
