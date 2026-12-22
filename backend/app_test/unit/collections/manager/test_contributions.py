"""Verify contribution attribution and withdrawal eligibility."""

from unittest.mock import Mock
from uuid import UUID, uuid4

import pytest

from backend.collections.manager.contributions import CollectionContributionPolicy
from backend.collections.models import QuestionCollectionLink
from backend.developer.model import DeveloperProfile
from backend.resources import Resource, ResourceType

ACTOR_ID = uuid4()
OTHER_ID = uuid4()


@pytest.mark.parametrize(
    ("resource_type", "owner_id", "expected"),
    [
        (ResourceType.QUESTION, ACTOR_ID, ACTOR_ID),
        (ResourceType.QUESTION, OTHER_ID, None),
        (ResourceType.QUESTION, None, None),
        (ResourceType.COLLECTION, ACTOR_ID, None),
        (None, None, None),
    ],
    ids=[
        "question-owner",
        "non-owner",
        "ownerless-question",
        "wrong-resource-type",
        "missing-question",
    ],
)
def test_contributor_id_requires_question_ownership(
    resource_type: ResourceType | None,
    owner_id: UUID | None,
    expected: UUID | None,
) -> None:
    """Only the question owner can authorize inherited access."""
    actor = Mock(spec=DeveloperProfile, id=ACTOR_ID)
    question = (
        Mock(spec=Resource, type=resource_type, owner_id=owner_id)
        if resource_type is not None
        else None
    )

    result = CollectionContributionPolicy.contributor_id(actor, question)

    assert result == expected


@pytest.mark.parametrize(
    ("owner_id", "contributor_id", "expected"),
    [
        (ACTOR_ID, ACTOR_ID, True),
        (ACTOR_ID, OTHER_ID, False),
        (ACTOR_ID, None, False),
        (OTHER_ID, ACTOR_ID, False),
        (None, ACTOR_ID, False),
    ],
    ids=[
        "original-contributor-still-owns-question",
        "different-contributor",
        "unattributed-link",
        "ownership-transferred",
        "ownerless-question",
    ],
)
def test_withdrawal_requires_attribution_and_current_ownership(
    owner_id: UUID | None,
    contributor_id: UUID | None,
    expected: bool,
) -> None:
    """Require the recorded contributor to still own the question."""
    actor = Mock(spec=DeveloperProfile, id=ACTOR_ID)
    question = Mock(
        spec=Resource,
        type=ResourceType.QUESTION,
        owner_id=owner_id,
    )
    link = Mock(
        spec=QuestionCollectionLink,
        contributed_by_id=contributor_id,
    )

    result = CollectionContributionPolicy.can_withdraw(actor, question, link)

    assert result is expected


def test_withdrawal_requires_existing_link() -> None:
    """Deny withdrawal when the membership no longer exists."""
    actor = Mock(spec=DeveloperProfile, id=ACTOR_ID)
    question = Mock(
        spec=Resource,
        type=ResourceType.QUESTION,
        owner_id=ACTOR_ID,
    )

    assert not CollectionContributionPolicy.can_withdraw(actor, question, None)


def test_withdrawal_requires_existing_question() -> None:
    """Deny withdrawal when the question resource is missing."""
    actor = Mock(spec=DeveloperProfile, id=ACTOR_ID)
    link = Mock(spec=QuestionCollectionLink, contributed_by_id=ACTOR_ID)

    assert not CollectionContributionPolicy.can_withdraw(actor, None, link)
