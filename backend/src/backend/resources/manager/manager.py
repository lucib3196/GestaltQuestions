from abc import ABC, abstractmethod
from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from sqlmodel import Session

from backend.interfaces.repository import Repository
from backend.resources.authorizer.authorizer import ResourceAuthorizer
from backend.resources.exceptions import ResourceNotFound
from backend.resources.models import Resource, ResourceStatus, ResourceType
from backend.resources.types import Actor, ResourceManagerPolicy, ResourceSubtype


class ResourceManager[
    ActorT: Actor,
    RecordT: ResourceSubtype,
    CreateT,
    UpdateT,
    ActionT,
](ABC):
    def __init__(
        self,
        session: Session,
        resources: Repository[Resource],
        records: Repository[RecordT],
        authorizer: ResourceAuthorizer[ActorT],
        *,
        resource_type: ResourceType,
        policy: ResourceManagerPolicy[ActionT],
    ) -> None:
        self._session = session
        self._resources = resources
        self._records = records
        self._authorizer = authorizer
        self._resource_type = resource_type
        self._policy = policy

    def get(self, actor: ActorT, resource_id: UUID) -> tuple[Resource, RecordT]:
        """Load the resource and subtype after checking the view action."""
        with self._rollback_on_error():
            return self._load(actor, resource_id, self._policy.view_action)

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
        status: ResourceStatus | None = None,
    ) -> tuple[Resource, RecordT]:
        """Apply shared status changes and subtype updates after authorization."""
        with self._rollback_on_error():
            resource, record = self._load(actor, resource_id, self._policy.edit_action)

            if status is not None:
                resource.status = status
                self._resources.edit(resource)

            if update is not None:
                self._apply_update(record, update)
                self._check_resource_id(record, resource_id)
                self._records.edit(record)

            self._session.commit()
            return resource, record

    def delete(self, actor: ActorT, resource_id: UUID) -> None:
        """Run subtype cleanup and delete both rows after authorization."""
        with self._rollback_on_error():
            resource, record = self._load(
                actor, resource_id, self._policy.delete_action
            )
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
        self, actor: ActorT, resource_id: UUID, action: ActionT
    ) -> tuple[Resource, RecordT]:
        """Validate the resource type and authorize before loading the subtype."""
        resource = self._resources.get(resource_id)
        if resource is None or resource.type != self._resource_type:
            raise ResourceNotFound(str(resource_id))

        self._authorizer.require_action(actor, resource_id, action, policy=self._policy)

        record = self._records.get(resource_id)
        if record is None:
            raise ResourceNotFound(str(resource_id))
        return resource, record

    @staticmethod
    def _check_resource_id(record: RecordT, resource_id: UUID) -> None:
        if record.id != resource_id:
            raise ValueError("Subtype must use the resource ID")

    @contextmanager
    def _rollback_on_error(self) -> Iterator[None]:
        try:
            yield
        except Exception:
            self._session.rollback()
            raise


class RecordResourceManager[ActorT: Actor, RecordT: ResourceSubtype, ActionT](
    ResourceManager[ActorT, RecordT, RecordT, RecordT, ActionT]
):
    """Use the subtype record as both the create payload and update input."""
