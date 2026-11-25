from collections.abc import Generator, Sequence
from contextlib import contextmanager
from uuid import UUID

from sqlmodel import Session, col, select

from backend.authorization import AccessLevel
from backend.authorization.resources.exceptions import (
    ResourceAccessDenied,
    ResourceAccessValidationError,
)
from backend.interfaces.repository import Repository
from backend.resources.models import Resource, ResourceAccess
from backend.resources.types import Actor


class AccessManager[ActorT: Actor]:
    def __init__(self, session: Session, access: Repository[ResourceAccess]) -> None:
        self._session = session
        self._access = access

    def get(self, grantee: ActorT, resource_id: UUID) -> ResourceAccess | None:
        """Find the grantee's direct grant for a resource."""
        statement = select(ResourceAccess).where(
            col(ResourceAccess.resource_id) == resource_id,
            col(ResourceAccess.granted_to_id) == grantee.id,
        )
        return self._session.exec(statement).one_or_none()

    def create(
        self, granter: ActorT, grantee: ActorT, resource_id: UUID, level: AccessLevel
    ) -> ResourceAccess:
        return self.batch_share_to(granter, [grantee], resource_id, level)[0]

    def update(
        self, granter: ActorT, grantee: ActorT, resource_id: UUID, level: AccessLevel
    ) -> ResourceAccess:
        return self.batch_update_to(granter, [grantee], resource_id, level)[0]

    def delete(self, granter: ActorT, grantee: ActorT, resource_id: UUID) -> bool:
        return self.batch_remove(granter, [grantee], resource_id)

    def batch_share_to(
        self,
        granter: ActorT,
        grantees: Sequence[ActorT],
        resource_id: UUID,
        level: AccessLevel,
    ) -> list[ResourceAccess]:
        return self._save_grants(granter, grantees, resource_id, level, create=True)

    def batch_update_to(
        self,
        granter: ActorT,
        grantees: Sequence[ActorT],
        resource_id: UUID,
        level: AccessLevel,
    ) -> list[ResourceAccess]:
        return self._save_grants(granter, grantees, resource_id, level, create=False)

    def batch_remove(
        self, granter: ActorT, grantees: Sequence[ActorT], resource_id: UUID
    ) -> bool:
        """Remove existing direct grants and report whether any were removed."""
        with self._transaction():
            self._require_owner(granter, resource_id)
            removed = False
            for grantee in grantees:
                grant = self.get(grantee, resource_id)
                if grant is not None:
                    self._access.delete(grant)
                    removed = True
            return removed

    def _save_grants(
        self,
        granter: ActorT,
        grantees: Sequence[ActorT],
        resource_id: UUID,
        level: AccessLevel,
        *,
        create: bool,
    ) -> list[ResourceAccess]:
        with self._transaction():
            self._require_owner(granter, resource_id)
            if level == AccessLevel.OWNER:
                raise ResourceAccessValidationError(
                    "Ownership comes from the resource owner",
                    resource_id=str(resource_id),
                )

            grants: list[ResourceAccess] = []
            for grantee in grantees:
                grant = self.get(grantee, resource_id)
                if create:
                    if grant is not None:
                        raise ResourceAccessValidationError(
                            "Access already exists",
                            resource_id=str(resource_id),
                            profile_id=str(grantee.id),
                        )
                    grant = self._access.add(
                        ResourceAccess(
                            resource_id=resource_id,
                            granted_by_id=granter.id,
                            granted_to_id=grantee.id,
                            access_level=level,
                        )
                    )
                else:
                    if grant is None:
                        raise ResourceAccessValidationError(
                            "Access does not exist",
                            resource_id=str(resource_id),
                            profile_id=str(grantee.id),
                        )
                    grant.access_level = level
                    grant = self._access.edit(grant)
                grants.append(grant)
            return grants

    def _require_owner(self, granter: ActorT, resource_id: UUID) -> None:
        """Lock the resource while checking ownership and changing grants."""
        resource = self._session.get(
            Resource, resource_id, populate_existing=True, with_for_update=True
        )
        if resource is None:
            raise ResourceAccessValidationError(
                "Resource does not exist", resource_id=str(resource_id)
            )
        if resource.owner_id != granter.id:
            raise ResourceAccessDenied(
                "Only the owner can modify access",
                resource_id=str(resource_id),
                profile_id=str(granter.id),
            )

    @contextmanager
    def _transaction(self) -> Generator[None, None, None]:
        try:
            yield
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
