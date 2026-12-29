"""Verify contribution attribution, retention, and withdrawal through CollectionManager."""

import pytest
from sqlmodel import Session

from app_test.factories.question_factory import MakeQuestion
from app_test.support.actors import DeveloperActor
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import Collection, QuestionCollectionLink
from backend.developer import DeveloperProfile
from backend.question import Question
from backend.resources import AccessLevel, Resource, ResourceGrantManager
from backend.resources.exceptions import ResourceAccessDenied


@pytest.fixture
def contributor(
    owned_collection: Collection,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    access: ResourceGrantManager[DeveloperProfile],
) -> DeveloperProfile:
    """Give another developer permission to contribute questions."""
    access.upsert(
        dev_owner.profile,
        dev_other.profile,
        owned_collection.id,
        AccessLevel.EDIT,
    )
    return dev_other.profile


@pytest.mark.parametrize(
    "owns_question",
    [True, False],
    ids=["owner", "non-owner"],
)
def test_add_question_records_only_owner_contributions(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
    contributor: DeveloperProfile,
    make_question: MakeQuestion,
    owns_question: bool,
) -> None:
    """Record attribution only when the contributor owns the question."""
    owner = contributor if owns_question else dev_owner.profile
    question = make_question(owner)
    expected = contributor.id if owns_question else None

    link = collection_manager.add_question(
        contributor, owned_collection.id, question.id
    )

    assert link.contributed_by_id == expected

    with Session(db_session.get_bind()) as persisted:
        saved = persisted.get(
            QuestionCollectionLink,
            (question.id, owned_collection.id),
        )
        assert saved is not None
        assert saved.contributed_by_id == expected


def test_revoking_contributor_access_preserves_contribution(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
    contributor: DeveloperProfile,
    access: ResourceGrantManager[DeveloperProfile],
    make_question: MakeQuestion,
) -> None:
    """Preserve contributions after removing collection access."""
    question = make_question(contributor)
    collection_manager.add_question(contributor, owned_collection.id, question.id)

    assert access.revoke_if_present(dev_owner.profile, contributor, owned_collection.id)
    assert access.get(contributor, owned_collection.id) is None

    with Session(db_session.get_bind()) as persisted:
        link = persisted.get(
            QuestionCollectionLink,
            (question.id, owned_collection.id),
        )
        assert link is not None
        assert link.contributed_by_id == contributor.id

        resource = persisted.get(Resource, question.id)
        assert resource is not None
        assert resource.owner_id == contributor.id


def test_removed_contributor_can_withdraw_own_question(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
    contributor: DeveloperProfile,
    access: ResourceGrantManager[DeveloperProfile],
    make_question: MakeQuestion,
) -> None:
    """Allow contributors to withdraw questions they still own."""
    question = make_question(contributor)
    collection_manager.add_question(contributor, owned_collection.id, question.id)
    assert access.revoke_if_present(dev_owner.profile, contributor, owned_collection.id)

    with pytest.raises(ResourceAccessDenied):
        collection_manager.get(contributor, owned_collection.id)

    assert collection_manager.remove_question(
        contributor, owned_collection.id, question.id
    )

    with Session(db_session.get_bind()) as persisted:
        assert (
            persisted.get(
                QuestionCollectionLink,
                (question.id, owned_collection.id),
            )
            is None
        )
        assert persisted.get(Question, question.id) is not None
        assert persisted.get(Resource, question.id) is not None


@pytest.mark.parametrize(
    "scenario",
    [
        "another-contributor",
        "ownership-transferred",
        "unattributed-link",
    ],
)
def test_removed_contributor_cannot_withdraw_ineligible_question(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
    contributor: DeveloperProfile,
    access: ResourceGrantManager[DeveloperProfile],
    make_question: MakeQuestion,
    scenario: str,
) -> None:
    """Require original attribution and continued ownership."""
    owner = dev_owner.profile
    question = make_question(
        owner if scenario == "another-contributor" else contributor
    )

    actor = contributor if scenario == "ownership-transferred" else owner
    collection_manager.add_question(actor, owned_collection.id, question.id)

    if scenario == "ownership-transferred":
        resource = db_session.get(Resource, question.id)
        assert resource is not None
        resource.owner_id = owner.id
        db_session.commit()

    assert access.revoke_if_present(owner, contributor, owned_collection.id)

    with pytest.raises(ResourceAccessDenied):
        collection_manager.remove_question(
            contributor, owned_collection.id, question.id
        )

    with Session(db_session.get_bind()) as persisted:
        assert (
            persisted.get(
                QuestionCollectionLink,
                (question.id, owned_collection.id),
            )
            is not None
        )
