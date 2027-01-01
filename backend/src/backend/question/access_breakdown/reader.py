"""Read collaborators and collection roles for question access breakdowns."""

from collections.abc import Collection, Iterable
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Nullable, and_, or_, select as sa_select
from sqlalchemy.orm import aliased
from sqlalchemy.sql import Subquery
from sqlmodel import Session, col, select

from backend.accounts import User
from backend.collections.models import (
    Collection as QuestionCollection,
    QuestionCollectionLink,
)
from backend.developer.model import DeveloperProfile
from backend.resources import AccessLevel, Resource, ResourceAccess, ResourceType


@dataclass(frozen=True, slots=True)
class AccessRecipient:
    """Identify a developer whose question access may be displayed."""

    profile_id: UUID
    user_id: UUID
    first_name: str
    last_name: str


@dataclass(frozen=True, slots=True)
class CollectionRole:
    """Describe a developer's role in an eligible collection."""

    collection_id: UUID
    collection_title: str
    collection_owner_id: UUID | None
    profile_id: UUID
    level: AccessLevel


class QuestionAccessReader:
    """Read collaborator identities and collection roles for a question."""

    def __init__(self, session: Session) -> None:
        """Use the caller's database session and read snapshot."""
        self._session = session

    def list_visible_recipients(
        self,
        question_id: UUID,
        owner_id: UUID,
        direct_profile_ids: Collection[UUID],
    ) -> list[AccessRecipient]:
        """Combine verified direct recipients with members of the owner's collections."""
        eligible = self._eligible_collections(question_id, owner_id)
        visible_members = (
            select(col(ResourceAccess.granted_to_id))
            .join(eligible, eligible.c.collection_id == col(ResourceAccess.resource_id))
            .where(eligible.c.owner_id == owner_id)
        )

        profile = col(DeveloperProfile.id)
        statement = (
            select(profile, col(User.id), col(User.first_name), col(User.last_name))
            .select_from(DeveloperProfile)
            .join(User, col(User.id) == col(DeveloperProfile.user_id))
            .where(
                profile != owner_id,
                or_(profile.in_(direct_profile_ids), profile.in_(visible_members)),
            )
            .order_by(col(User.id))
        )
        rows = self._session.exec(statement)
        return [
            AccessRecipient(profile_id, user_id, first_name, last_name)
            for profile_id, user_id, first_name, last_name in rows
        ]

    def list_collection_roles(
        self,
        question_id: UUID,
        owner_id: UUID,
        profile_ids: Collection[UUID],
    ) -> list[CollectionRole]:
        """Read all eligible roles for selected profiles before filtering private paths."""
        recipients = set(profile_ids)
        eligible = self._eligible_collections(question_id, owner_id)
        grantee = col(ResourceAccess.granted_to_id)
        statement = (
            sa_select(
                eligible.c.collection_id,
                eligible.c.owner_id,
                col(QuestionCollection.title),
                Nullable(grantee),
                Nullable(col(ResourceAccess.access_level)),
            )
            .select_from(eligible)
            .join(
                QuestionCollection,
                col(QuestionCollection.id) == eligible.c.collection_id,
            )
            .outerjoin(
                ResourceAccess,
                and_(
                    col(ResourceAccess.resource_id) == eligible.c.collection_id,
                    grantee.in_(recipients),
                ),
            )
            .where(or_(grantee.is_not(None), eligible.c.owner_id.in_(recipients)))
            .order_by(eligible.c.collection_id)
        )
        rows = self._session.execute(statement).tuples()
        return self._collection_roles(rows, recipients)

    @staticmethod
    def _eligible_collections(question_id: UUID, owner_id: UUID) -> Subquery:
        """Select collections to which the current question owner contributed."""
        link = QuestionCollectionLink
        question = aliased(Resource)
        collection = aliased(Resource)
        return (
            select(col(link.collection_id), col(collection.owner_id))
            .select_from(link)
            .join(question, col(question.id) == col(link.question_id))
            .join(collection, col(collection.id) == col(link.collection_id))
            .where(
                col(link.question_id) == question_id,
                col(question.owner_id) == owner_id,
                col(question.type) == ResourceType.QUESTION,
                col(collection.type) == ResourceType.COLLECTION,
                col(QuestionCollectionLink.contributed_by_id) == col(question.owner_id),
            )
            .subquery()
        )

    @staticmethod
    def _collection_roles(
        rows: Iterable[tuple[UUID, UUID | None, str, UUID | None, AccessLevel | None]],
        recipients: set[UUID],
    ) -> list[CollectionRole]:
        """Return one role per collection and profile, giving ownership precedence."""
        roles: dict[tuple[UUID, UUID], CollectionRole] = {}
        for collection_id, owner_id, title, grantee_id, level in rows:
            if grantee_id is not None and level is not None and grantee_id != owner_id:
                roles[collection_id, grantee_id] = CollectionRole(
                    collection_id, title, owner_id, grantee_id, level
                )
            if owner_id is not None and owner_id in recipients:
                roles[collection_id, owner_id] = CollectionRole(
                    collection_id, title, owner_id, owner_id, AccessLevel.OWNER
                )
        return list(roles.values())
