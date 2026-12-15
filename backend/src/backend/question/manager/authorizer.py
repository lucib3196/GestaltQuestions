from enum import StrEnum
from uuid import UUID

from sqlalchemy import case
from sqlmodel import Session, col, select

from backend.collections.models import QuestionCollectionLink
from backend.developer.model import DeveloperProfile
from backend.resources.access.access import AccessManager
from backend.resources.authorizer.authorizer import (
    ACCESS_RANK,
    ResourceAccessPolicy,
    ResourceAuthorizer,
)
from backend.resources.models import AccessLevel, Resource, ResourceAccess, ResourceType
from backend.resources.repository.repositories import ResourceRepository
from backend.resources.resolvers.direct_access import DirectResourceAccessResolver
from backend.resources.resolvers.published_access import PublishedResourceAccessResolver
from backend.resources.types import Actor


class QuestionAction(StrEnum):
    """Actions supported by the question access policy."""

    VIEW = "view"
    COPY = "copy"
    UPDATE = "update"
    DELETE = "delete"
    READ_FILE = "read_file"
    WRITE_FILE = "write_file"
    DELETE_FILE = "delete_file"
    RENAME_FILE = "rename_file"
    UPLOAD_FILES = "upload_files"
    DOWNLOAD = "download"


QuestionPolicy = ResourceAccessPolicy[QuestionAction](
    view_action=QuestionAction.VIEW,
    edit_action=QuestionAction.UPDATE,
    delete_action=QuestionAction.DELETE,
    required_levels={
        # DATABASE FOCUSED
        QuestionAction.VIEW: AccessLevel.VIEW,
        QuestionAction.COPY: AccessLevel.VIEW,
        QuestionAction.UPDATE: AccessLevel.EDIT,
        QuestionAction.DELETE: AccessLevel.FULL,
        # FileManagement Focused
        QuestionAction.READ_FILE: AccessLevel.VIEW,
        QuestionAction.WRITE_FILE: AccessLevel.EDIT,
        QuestionAction.DELETE_FILE: AccessLevel.EDIT,
        QuestionAction.RENAME_FILE: AccessLevel.EDIT,
        QuestionAction.UPLOAD_FILES: AccessLevel.EDIT,
        # GENERAL
        QuestionAction.DOWNLOAD: AccessLevel.VIEW,
    },
    allow_published_view=True,
)


class InheritedCollectionAccess[ActorT: Actor]:
    def __init__(
        self,
        session: Session,
        resources: ResourceRepository,
        grants: AccessManager[ActorT],
    ) -> None:
        self._session = session
        self._resources = resources
        self._direct = DirectResourceAccessResolver(
            resources, grants, resource_type=ResourceType.QUESTION
        )

    def resolve_access_level(
        self, actor: ActorT, resource_id: UUID
    ) -> AccessLevel | None:
        question = self._resources.get(resource_id)
        if question is None or question.type != ResourceType.QUESTION:
            return None
        direct = self._direct.resolve_access_level(actor, resource_id)
        collection_grant = self._collection_access(actor, resource_id)
        # Returns the highest either direct or based on collection
        return max(
            (level for level in (direct, collection_grant) if level is not None),
            key=ACCESS_RANK.__getitem__,
            default=None,
        )

    def _collection_access(
        self, actor: ActorT, question_id: UUID
    ) -> AccessLevel | None:
        """Return the actor's strongest matching collection grant."""
        level = col(ResourceAccess.access_level)
        statement = (
            select(ResourceAccess)
            .join(Resource, col(ResourceAccess.resource_id) == col(Resource.id))
            .join(
                QuestionCollectionLink,
                col(QuestionCollectionLink.collection_id) == col(Resource.id),
            )
            .where(
                col(Resource.type) == ResourceType.COLLECTION,
                col(QuestionCollectionLink.question_id) == question_id,
                col(ResourceAccess.granted_to_id) == actor.id,
                level.in_((AccessLevel.EDIT, AccessLevel.FULL)),
            )
            .order_by(
                case((level == AccessLevel.FULL, 0), else_=1),
                col(ResourceAccess.resource_id),
            )
            .limit(1)
        )
        resource_access = self._session.exec(statement).first()
        return resource_access.access_level if resource_access else None


class QuestionAuthorizer(ResourceAuthorizer[DeveloperProfile, QuestionAction]):
    """Authorize question actions using the question access policy."""

    def __init__(
        self,
        resources: ResourceRepository,
        grants: AccessManager[DeveloperProfile],
    ) -> None:
        """Bind the question policy and resolver."""
        super().__init__(
            access=PublishedResourceAccessResolver(
                resources, grants, resource_type=ResourceType.QUESTION
            ),
            policy=QuestionPolicy,
        )
