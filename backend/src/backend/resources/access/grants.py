from collections.abc import Generator, Sequence
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy.sql.elements import ColumnElement
from sqlmodel import Session, col, select

from backend.resources.exceptions import (
    ResourceAccessDenied,
    ResourceAccessValidationError,
)
from backend.resources.models import AccessLevel, Resource, ResourceAccess, ResourceType
from backend.resources.repository import ResourceAccessRepository
from backend.resources.types import Actor


class ResourceGrantManager[ActorT: Actor]:
    """Manage direct grants issued by resource owners."""

    def __init__(self, session: Session, access: ResourceAccessRepository) -> None:
        """Bind grant operations to the repository and its session."""
        self._session = session
        self._access = access

    def get(self, grantee: ActorT, resource_id: UUID) -> ResourceAccess | None:
        """Find the grantee's direct grant for a resource."""
        return self._access.get_grant(grantee.id, resource_id)

    def upsert(
        self, granter: ActorT, grantee: ActorT, resource_id: UUID, level: AccessLevel
    ) -> ResourceAccess:
        """Create or update the recipient's direct grant."""
        return self.upsert_many(granter, [grantee], resource_id, level)[0]

    def grant(
        self, granter: ActorT, grantee: ActorT, resource_id: UUID, level: AccessLevel
    ) -> ResourceAccess:
        """Create a direct grant for a recipient who has no existing grant."""
        return self._save_grants(
            granter,
            [grantee],
            [resource_id],
            level,
            allow_create=True,
            allow_update=False,
        )[0]

    def update(
        self, granter: ActorT, grantee: ActorT, resource_id: UUID, level: AccessLevel
    ) -> ResourceAccess:
        """Change the level of an existing direct grant."""
        return self.update_many(granter, [grantee], resource_id, level)[0]

    def revoke_if_present(
        self, granter: ActorT, grantee: ActorT, resource_id: UUID
    ) -> bool:
        """Remove a direct grant if present and report whether it existed."""
        return self.revoke_many(granter, [grantee], resource_id)

    def revoke(
        self, granter: ActorT, grantee: ActorT, resource_id: UUID
    ) -> ResourceAccess:
        """Remove a direct grant and return the row removed by the transaction."""
        with self._transaction():
            self._require_owner(granter, resource_id)
            if grantee.id == granter.id:
                raise ResourceAccessValidationError(
                    "Cannot revoke owner access",
                    resource_id=str(resource_id),
                    profile_id=str(grantee.id),
                )
            grant = self.get(grantee, resource_id)
            if grant is None:
                raise ResourceAccessValidationError(
                    "Access does not exist",
                    resource_id=str(resource_id),
                    profile_id=str(grantee.id),
                )
            self._access.delete(grant)
            return grant

    def upsert_many(
        self,
        granter: ActorT,
        grantees: Sequence[ActorT],
        resource_id: UUID,
        level: AccessLevel,
    ) -> list[ResourceAccess]:
        """Create or update grants for multiple recipients on one resource."""
        return self.upsert_for_resources(granter, grantees, [resource_id], level)

    def upsert_for_resources(
        self,
        granter: ActorT,
        grantees: Sequence[ActorT],
        resource_ids: Sequence[UUID],
        level: AccessLevel,
    ) -> list[ResourceAccess]:
        """Give each recipient the same access level on each resource."""
        return self._save_grants(
            granter, grantees, resource_ids, level, allow_create=True
        )

    def grant_for_resources(
        self,
        granter: ActorT,
        grantees: Sequence[ActorT],
        resource_ids: Sequence[UUID],
        level: AccessLevel,
    ) -> list[ResourceAccess]:
        """Create direct grants without modifying existing permissions."""
        return self._save_grants(
            granter,
            grantees,
            resource_ids,
            level,
            allow_create=True,
            allow_update=False,
        )

    def update_many(
        self,
        granter: ActorT,
        grantees: Sequence[ActorT],
        resource_id: UUID,
        level: AccessLevel,
    ) -> list[ResourceAccess]:
        """Update existing grants for multiple recipients on one resource."""
        return self._save_grants(
            granter, grantees, [resource_id], level, allow_create=False
        )

    def revoke_many(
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

    def list_granted_by(
        self, actor: ActorT, *, resource_type: ResourceType | None = None
    ) -> list[tuple[ResourceAccess, ResourceType]]:
        """List direct grants issued by the actor."""
        return self._list_shares(
            col(ResourceAccess.granted_by_id) == actor.id, resource_type
        )

    def list_granted_to(
        self, actor: ActorT, *, resource_type: ResourceType | None = None
    ) -> list[tuple[ResourceAccess, ResourceType]]:
        """List direct grants received by the actor."""
        return self._list_shares(
            col(ResourceAccess.granted_to_id) == actor.id, resource_type
        )

    def _list_shares(
        self, condition: ColumnElement[bool], resource_type: ResourceType | None
    ) -> list[tuple[ResourceAccess, ResourceType]]:
        """Load matching grants alongside their resource types."""
        stmt = (
            select(ResourceAccess, col(Resource.type))
            .join(Resource, col(Resource.id) == col(ResourceAccess.resource_id))
            .where(condition)
            .order_by(col(ResourceAccess.created_at).desc(), col(ResourceAccess.id))
        )
        if resource_type is not None:
            stmt = stmt.where(col(Resource.type) == resource_type)

        return [(grant, kind) for grant, kind in self._session.exec(stmt)]

    def _save_grants(
        self,
        granter: ActorT,
        grantees: Sequence[ActorT],
        resource_ids: Sequence[UUID],
        level: AccessLevel,
        *,
        allow_create: bool,
        allow_update: bool = True,
    ) -> list[ResourceAccess]:
        ids = list(dict.fromkeys(resource_ids))
        if not ids:
            return []

        recipient_ids = list(dict.fromkeys(grantee.id for grantee in grantees))

        with self._transaction():
            for resource_id in sorted(ids):
                self._require_owner(granter, resource_id)

            if level == AccessLevel.OWNER:
                raise ResourceAccessValidationError(
                    "Ownership comes from the resource owner",
                    resource_id=str(ids[0]),
                )

            if not recipient_ids:
                return []

            statement = (
                select(ResourceAccess)
                .where(
                    col(ResourceAccess.resource_id).in_(ids),
                    col(ResourceAccess.granted_to_id).in_(recipient_ids),
                )
                .execution_options(populate_existing=True)
            )
            existing = {
                (grant.resource_id, grant.granted_to_id): grant
                for grant in self._session.exec(statement)
            }

            grants: list[ResourceAccess] = []
            for resource_id in ids:
                for recipient_id in recipient_ids:
                    grant = existing.get((resource_id, recipient_id))
                    if grant is None:
                        if not allow_create:
                            raise ResourceAccessValidationError(
                                "Access does not exist",
                                resource_id=str(resource_id),
                                profile_id=str(recipient_id),
                            )
                        grant = self._access.add(
                            ResourceAccess(
                                resource_id=resource_id,
                                granted_by_id=granter.id,
                                granted_to_id=recipient_id,
                                access_level=level,
                            )
                        )
                    else:
                        if not allow_update:
                            raise ResourceAccessValidationError(
                                "Access already exists",
                                resource_id=str(resource_id),
                                profile_id=str(recipient_id),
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
