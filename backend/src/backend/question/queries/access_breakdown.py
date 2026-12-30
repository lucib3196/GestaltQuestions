"""Set-based reads for a question owner's access breakdown."""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import aliased
from sqlalchemy.sql import Select
from sqlmodel import col

from backend.accounts import User
from backend.collections.models import (
    Collection as QuestionCollection,
    QuestionCollectionLink,
)
from backend.developer.model import DeveloperProfile
from backend.question.queries.memberships import QuestionCollectionMemberships
from backend.resources import Resource, ResourceAccess, ResourceType


def get_direct_grants(question_id: UUID, actor_id: UUID) -> Select:
    """Keep the question row even when there are no direct collaborators."""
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
            col(Resource.id) == question_id, col(Resource.type) == ResourceType.QUESTION
        )
    )


def _eligible_collections(question_id: UUID, actor_id: UUID) -> Select:
    """Find collections to which the question owner delegated access."""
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
            col(question.owner_id) == actor_id,
            QuestionCollectionMemberships.eligible_link(question, collection),
        )
    )


def get_visible_recipients(
    question_id: UUID, actor_id: UUID, direct_ids: Collection[UUID]
) -> Select:
    """Include inherited-only identities solely from the caller's own rosters."""
    eligible = _eligible_collections(question_id, actor_id).subquery()
    visible_members = (
        select(col(ResourceAccess.granted_to_id))
        .join(eligible, eligible.c.collection_id == col(ResourceAccess.resource_id))
        .where(eligible.c.owner_id == actor_id)
    )
    profile = col(DeveloperProfile.id)
    return (
        select(
            profile.label("profile_id"),
            col(User.id).label("user_id"),
            col(User.first_name),
            col(User.last_name),
        )
        .select_from(DeveloperProfile)
        .join(User, col(User.id) == col(DeveloperProfile.user_id))
        .where(
            profile != actor_id,
            or_(profile.in_(direct_ids), profile.in_(visible_members)),
        )
        .order_by(col(User.id))
    )


def get_eligible_collection_paths(
    question_id: UUID, actor_id: UUID, recipient_ids: Collection[UUID]
) -> Select:
    """Load memberships and ownership only for previously visible recipients."""
    eligible = _eligible_collections(question_id, actor_id).subquery()
    recipient = col(ResourceAccess.granted_to_id)
    return (
        select(
            eligible.c.collection_id,
            eligible.c.owner_id,
            col(QuestionCollection.title),
            recipient,
            col(ResourceAccess.access_level),
        )
        .select_from(eligible)
        .join(
            QuestionCollection, col(QuestionCollection.id) == eligible.c.collection_id
        )
        .outerjoin(
            ResourceAccess,
            and_(
                col(ResourceAccess.resource_id) == eligible.c.collection_id,
                recipient.in_(recipient_ids),
            ),
        )
        .where(or_(recipient.is_not(None), eligible.c.owner_id.in_(recipient_ids)))
        .order_by(eligible.c.collection_id)
    )


def get_account_grant(question_id: UUID, user_id: UUID) -> Select:
    """Find an existing direct grant using an account ID, without a roster lookup."""
    return (
        select(col(ResourceAccess.granted_to_id), col(ResourceAccess.access_level))
        .join(
            DeveloperProfile,
            col(DeveloperProfile.id) == col(ResourceAccess.granted_to_id),
        )
        .where(
            col(ResourceAccess.resource_id) == question_id,
            col(DeveloperProfile.user_id) == user_id,
        )
    )
