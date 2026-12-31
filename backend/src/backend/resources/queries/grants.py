from abc import ABC, abstractmethod
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.sql import Select
from sqlmodel import col

from backend.resources.models import Resource, ResourceAccess, ResourceType


class ResourceGrantQueries(ABC):
    """Build direct grant queries for shared resources."""

    def __init__(self, resource_type: ResourceType):
        self._resource_type = resource_type

    @abstractmethod
    def get_account_grant(self, resource_id: UUID, actor_id: UUID) -> Select:
        raise NotImplementedError("")

    def get_direct_grants(self, resource_id: UUID, actor_id: UUID):
        """Keep the resource row even when there are no direct collaborators."""
        return (
            select(
                col(Resource.owner_id),
                col(Resource.status),
                col(ResourceAccess.granted_to_id),
                col(ResourceAccess.access_level),
            )
            .select_from(Resource)
            .outerjoin(
                ResourceAccess,
                and_(
                    col(ResourceAccess.resource_id) == col(Resource.id),
                    col(Resource.owner_id) == actor_id,
                    col(ResourceAccess.granted_to_id) != actor_id,
                ),
            )
            .where(
                col(Resource.id) == resource_id,
                col(Resource.type) == self._resource_type,
            )
        )
