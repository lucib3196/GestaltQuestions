"""Verify inherited question access against persisted contributions and grants."""

import pytest
from sqlmodel import Session

from app_test.factories.developer_factory import MakeDeveloperProfile
from app_test.factories.question_factory import MakeQuestion
from app_test.factories.user_factory import MakeUser
from app_test.support.actors import DeveloperActor
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import Collection, QuestionCollectionCreate
from backend.developer import DeveloperProfile
from backend.question.resolvers.collection_access import (
    CollectionQuestionAccessResolver,
)
from backend.resources import AccessLevel, AccessManager, Resource


@pytest.fixture
def resolver(db_session: Session) -> CollectionQuestionAccessResolver:
    """Resolve collection permissions against the test database."""
    return CollectionQuestionAccessResolver(db_session)


@pytest.fixture
def contributor(
    make_user: MakeUser,
    make_developer_profile: MakeDeveloperProfile,
) -> DeveloperProfile:
    """Create a third developer who owns contributed questions."""
    return make_developer_profile(make_user())


@pytest.fixture
def collection(
    collection_manager: CollectionManager,
    dev_owner: DeveloperActor,
) -> Collection:
    """Create a collection owned by the default developer."""
    _, record = collection_manager.create(
        dev_owner.profile,
        QuestionCollectionCreate(title="Shared collection"),
    )
    return record


@pytest.mark.parametrize(
    "existing_collaborator",
    [True, False],
    ids=["existing-collaborator", "future-collaborator"],
)
def test_contributions_survive_contributor_removal(
    resolver: CollectionQuestionAccessResolver,
    collection_manager: CollectionManager,
    collection: Collection,
    resource_grants: AccessManager[DeveloperProfile],
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    contributor: DeveloperProfile,
    make_question: MakeQuestion,
    existing_collaborator: bool,
) -> None:
    """Preserve inheritance for current and future collaborators."""
    owner, recipient = dev_owner.profile, dev_other.profile
    question = make_question(contributor)

    resource_grants.create(owner, contributor, collection.id, AccessLevel.EDIT)

    if existing_collaborator:
        resource_grants.create(owner, recipient, collection.id, AccessLevel.VIEW)

    collection_manager.add_question(contributor, collection.id, question.id)

    expected = AccessLevel.VIEW if existing_collaborator else None
    assert resolver.resolve_access_level(recipient, question.id) == expected

    assert resource_grants.delete(owner, contributor, collection.id)

    assert resolver.resolve_access_level(recipient, question.id) == expected

    if not existing_collaborator:
        resource_grants.create(owner, recipient, collection.id, AccessLevel.VIEW)

    assert resolver.resolve_access_level(recipient, question.id) == AccessLevel.VIEW

    assert resolver.resolve_access_level(owner, question.id) == AccessLevel.EDIT

    assert collection_manager.remove_question(contributor, collection.id, question.id)

    assert resolver.resolve_access_level(recipient, question.id) is None
    assert resolver.resolve_access_level(owner, question.id) is None


def test_non_owner_contribution_does_not_delegate_access(
    resolver: CollectionQuestionAccessResolver,
    collection_manager: CollectionManager,
    collection: Collection,
    resource_grants: AccessManager[DeveloperProfile],
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    contributor: DeveloperProfile,
    make_question: MakeQuestion,
) -> None:
    """Prevent non-owners from delegating question permissions."""
    owner, recipient = dev_owner.profile, dev_other.profile
    question = make_question(contributor)

    resource_grants.create(contributor, owner, question.id, AccessLevel.FULL)
    resource_grants.create(owner, recipient, collection.id, AccessLevel.FULL)

    link = collection_manager.add_question(owner, collection.id, question.id)

    assert link.contributed_by_id is None
    assert resolver.resolve_access_level(recipient, question.id) is None
    assert resolver.resolve_access_level(owner, question.id) is None


@pytest.mark.parametrize(
    "ownerless",
    [False, True],
    ids=["ownership-transferred", "ownership-removed"],
)
def test_ownership_change_invalidates_inheritance(
    resolver: CollectionQuestionAccessResolver,
    collection_manager: CollectionManager,
    collection: Collection,
    db_session: Session,
    resource_grants: AccessManager[DeveloperProfile],
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    contributor: DeveloperProfile,
    make_question: MakeQuestion,
    ownerless: bool,
) -> None:
    """Invalidate delegation when the original contributor loses ownership."""
    owner, recipient = dev_owner.profile, dev_other.profile
    question = make_question(contributor)

    resource_grants.create(owner, contributor, collection.id, AccessLevel.EDIT)
    resource_grants.create(owner, recipient, collection.id, AccessLevel.EDIT)
    collection_manager.add_question(contributor, collection.id, question.id)

    assert resolver.resolve_access_level(recipient, question.id) == AccessLevel.EDIT

    resource = db_session.get(Resource, question.id)
    assert resource is not None
    resource.owner_id = None if ownerless else owner.id
    db_session.commit()

    assert resolver.resolve_access_level(recipient, question.id) is None


def test_ownerless_question_cannot_propagate_access(
    resolver: CollectionQuestionAccessResolver,
    collection_manager: CollectionManager,
    collection: Collection,
    resource_grants: AccessManager[DeveloperProfile],
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_question: MakeQuestion,
) -> None:
    """Reject inheritance when ownership and attribution are both absent."""
    owner, recipient = dev_owner.profile, dev_other.profile
    question = make_question(None)

    resource_grants.create(owner, recipient, collection.id, AccessLevel.FULL)
    link = collection_manager.add_question(owner, collection.id, question.id)

    assert link.contributed_by_id is None
    assert resolver.resolve_access_level(recipient, question.id) is None
    assert resolver.resolve_access_level(owner, question.id) is None


def test_ineligible_membership_cannot_elevate_access(
    resolver: CollectionQuestionAccessResolver,
    collection_manager: CollectionManager,
    collection: Collection,
    resource_grants: AccessManager[DeveloperProfile],
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    contributor: DeveloperProfile,
    make_question: MakeQuestion,
) -> None:
    """Consider only eligible memberships when ranking permissions."""
    owner, recipient = dev_owner.profile, dev_other.profile
    question = make_question(contributor)

    _, other = collection_manager.create(
        owner, QuestionCollectionCreate(title="Unattributed collection")
    )

    resource_grants.create(owner, contributor, collection.id, AccessLevel.EDIT)
    resource_grants.create(owner, recipient, collection.id, AccessLevel.VIEW)
    resource_grants.create(owner, recipient, other.id, AccessLevel.FULL)

    collection_manager.add_question(contributor, collection.id, question.id)
    collection_manager.add_question(owner, other.id, question.id)

    assert resolver.resolve_access_level(recipient, question.id) == AccessLevel.VIEW

    assert resource_grants.delete(owner, recipient, collection.id)

    assert resolver.resolve_access_level(recipient, question.id) is None
