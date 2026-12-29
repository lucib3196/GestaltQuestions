"""Compare SQL visibility with the authorization used for individual questions."""

import pytest
from sqlmodel import Session

from app_test.factories.question_factory import MakeQuestion
from app_test.support.actors import DeveloperActor
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import QuestionCollectionCreate
from backend.developer.model import DeveloperProfile
from backend.question.manager import QuestionManager
from backend.question.queries.visibility import QuestionVisibilityQuery
from backend.resources import AccessLevel, ResourceGrantManager, ResourceStatus
from backend.resources.exceptions import ResourceAccessDenied


@pytest.mark.parametrize("status", list(ResourceStatus))
def test_visible_ids_match_question_detail_authorization(
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_question: MakeQuestion,
    collection_manager: CollectionManager,
    resource_grants: ResourceGrantManager[DeveloperProfile],
    question_manager: QuestionManager,
    status: ResourceStatus,
) -> None:
    """Compare owners, grantees, unrelated readers and readers without profiles."""
    owner, reader = dev_owner.profile, dev_other.profile
    direct = make_question(owner, status=status)
    inherited = make_question(owner, status=status)
    unrelated = make_question(owner, status=status)
    ownerless = make_question(status=status)
    _, collection = collection_manager.create(
        owner, QuestionCollectionCreate(title="Shared")
    )
    collection_manager.add_question(owner, collection.id, inherited.id)
    resource_grants.upsert(owner, reader, collection.id, AccessLevel.VIEW)
    resource_grants.upsert(owner, reader, direct.id, AccessLevel.VIEW)

    for actor in (None, reader, owner):
        expected = set()
        for question in (direct, inherited, unrelated, ownerless):
            try:
                question_manager.get_details(actor, question.id)
            except ResourceAccessDenied:
                continue
            expected.add(question.id)
        visible = QuestionVisibilityQuery.visible_ids(actor.id if actor else None)
        assert set(db_session.exec(visible)) == expected


def test_visibility_tracks_independent_grants_and_contributions(
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_question: MakeQuestion,
    collection_manager: CollectionManager,
    resource_grants: ResourceGrantManager[DeveloperProfile],
) -> None:
    """Keep a draft visible until the last eligible access path disappears."""
    owner, reader = dev_owner.profile, dev_other.profile
    question = make_question(owner)
    _, collection = collection_manager.create(
        owner, QuestionCollectionCreate(title="Shared")
    )
    _, other = collection_manager.create(
        reader, QuestionCollectionCreate(title="Other")
    )
    collection_manager.add_question(owner, collection.id, question.id)
    resource_grants.upsert(owner, reader, collection.id, AccessLevel.EDIT)
    resource_grants.upsert(owner, reader, question.id, AccessLevel.VIEW)
    collection_manager.add_question(reader, other.id, question.id)
    visible = QuestionVisibilityQuery.visible_ids(reader.id)
    assert db_session.exec(visible).all() == [question.id]
    resource_grants.revoke(owner, reader, question.id)
    assert db_session.exec(visible).all() == [question.id]
    assert collection_manager.get_questions_in_collection(reader, other.id) == [
        question
    ]

    resource_grants.revoke(owner, reader, collection.id)
    assert db_session.exec(visible).all() == []
    assert collection_manager.get_questions_in_collection(reader, other.id) == []

    resource_grants.upsert(owner, reader, collection.id, AccessLevel.VIEW)
    assert db_session.exec(visible).all() == [question.id]
    collection_manager.remove_question(owner, collection.id, question.id)
    assert db_session.exec(visible).all() == []
