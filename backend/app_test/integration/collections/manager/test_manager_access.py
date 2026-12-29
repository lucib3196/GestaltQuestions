"""Exercise the collection policy with real ownership and direct grants."""

import pytest
from sqlmodel import Session

from app_test.factories.question_factory import MakeQuestion
from app_test.support.actors import DeveloperActor
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import (
    Collection,
    QuestionCollectionLink,
    QuestionCollectionUpdate,
)
from backend.developer import DeveloperProfile
from backend.question import Question
from backend.resources import (
    AccessLevel,
    Resource,
    ResourceGrantManager,
    ResourceStatus,
)
from backend.resources.exceptions import ResourceAccessDenied


@pytest.fixture(
    params=[
        None,
        AccessLevel.VIEW,
        AccessLevel.EDIT,
        AccessLevel.FULL,
        AccessLevel.OWNER,
    ],
    ids=["unshared", "view", "edit", "full", "owner"],
)
def requester(
    request: pytest.FixtureRequest,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    access: ResourceGrantManager[DeveloperProfile],
) -> tuple[DeveloperProfile, AccessLevel | None]:
    """Resolve the owner or grant the other developer the requested level."""
    level = request.param
    if level == AccessLevel.OWNER:
        return dev_owner.profile, level
    if level is not None:
        access.upsert(dev_owner.profile, dev_other.profile, owned_collection.id, level)
    return dev_other.profile, level


def test_view_requires_at_least_view_access(
    collection_manager: CollectionManager,
    owned_collection: Collection,
    requester: tuple[DeveloperProfile, AccessLevel | None],
) -> None:
    actor, level = requester

    if level is None:
        with pytest.raises(ResourceAccessDenied, match="Requires view access"):
            collection_manager.get(actor, owned_collection.id)
    else:
        resource, collection = collection_manager.get(actor, owned_collection.id)
        assert resource.id == collection.id == owned_collection.id


def test_edit_requires_full_or_owner_access(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    requester: tuple[DeveloperProfile, AccessLevel | None],
) -> None:
    actor, level = requester
    allowed = level in {AccessLevel.FULL, AccessLevel.OWNER}
    update = QuestionCollectionUpdate(title="Changed")

    if allowed:
        collection_manager.edit(actor, owned_collection.id, update)
    else:
        with pytest.raises(ResourceAccessDenied, match="Requires full access"):
            collection_manager.edit(actor, owned_collection.id, update)

    with Session(db_session.get_bind()) as persisted:
        collection = persisted.get(Collection, owned_collection.id)
        assert collection is not None
        assert collection.title == ("Changed" if allowed else "Practice")


def test_delete_requires_owner_access(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    requester: tuple[DeveloperProfile, AccessLevel | None],
) -> None:
    actor, level = requester

    if level == AccessLevel.OWNER:
        collection_manager.delete(actor, owned_collection.id)
    else:
        with pytest.raises(ResourceAccessDenied, match="Requires owner access"):
            collection_manager.delete(actor, owned_collection.id)

    with Session(db_session.get_bind()) as persisted:
        assert (persisted.get(Collection, owned_collection.id) is None) == (
            level == AccessLevel.OWNER
        )
        assert (persisted.get(Resource, owned_collection.id) is None) == (
            level == AccessLevel.OWNER
        )


def test_question_listing_requires_collection_and_question_access(
    collection_manager: CollectionManager,
    owned_collection: Collection,
    linked_question: Question,
    requester: tuple[DeveloperProfile, AccessLevel | None],
) -> None:
    actor, level = requester

    if level is None:
        with pytest.raises(ResourceAccessDenied, match="Requires view access"):
            collection_manager.get_questions_in_collection(actor, owned_collection.id)
    else:
        questions = collection_manager.get_questions_in_collection(
            actor, owned_collection.id
        )
        # The fixture links a draft without an owner-authorized contribution.
        expected = [linked_question.id] if level == AccessLevel.OWNER else []
        assert [question.id for question in questions] == expected


def test_adding_question_requires_edit_full_or_owner_access(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    make_question: MakeQuestion,
    dev_owner: DeveloperActor,
    requester: tuple[DeveloperProfile, AccessLevel | None],
) -> None:
    actor, level = requester
    question = make_question(dev_owner.profile)
    allowed = level in {AccessLevel.EDIT, AccessLevel.FULL, AccessLevel.OWNER}

    if allowed:
        collection_manager.add_question(actor, owned_collection.id, question.id)
    else:
        with pytest.raises(ResourceAccessDenied, match="Requires edit access"):
            collection_manager.add_question(actor, owned_collection.id, question.id)

    with Session(db_session.get_bind()) as persisted:
        link = persisted.get(QuestionCollectionLink, (question.id, owned_collection.id))
        assert (link is not None) == allowed


def test_removing_question_requires_edit_full_or_owner_access(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    linked_question: Question,
    requester: tuple[DeveloperProfile, AccessLevel | None],
) -> None:
    actor, level = requester
    allowed = level in {AccessLevel.EDIT, AccessLevel.FULL, AccessLevel.OWNER}

    if allowed:
        assert (
            collection_manager.remove_question(
                actor, owned_collection.id, linked_question.id
            )
            is True
        )
    else:
        with pytest.raises(ResourceAccessDenied, match="Requires edit access"):
            collection_manager.remove_question(
                actor, owned_collection.id, linked_question.id
            )

    with Session(db_session.get_bind()) as persisted:
        link = persisted.get(
            QuestionCollectionLink, (linked_question.id, owned_collection.id)
        )
        assert (link is None) == allowed


@pytest.mark.parametrize(
    "anonymous", [False, True], ids=["other-developer", "anonymous"]
)
def test_published_collection_details_are_readable_without_grant(
    collection_manager: CollectionManager,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    anonymous: bool,
) -> None:
    collection_manager.edit(
        dev_owner.profile, owned_collection.id, status=ResourceStatus.PUBLISHED
    )

    resource, collection = collection_manager.get_details(
        None if anonymous else dev_other.profile, owned_collection.id
    )

    assert collection.id == owned_collection.id
    assert resource.status == ResourceStatus.PUBLISHED
    with pytest.raises(ResourceAccessDenied):
        collection_manager.get(dev_other.profile, owned_collection.id)


@pytest.mark.parametrize(
    "operation", ["edit", "delete", "add_question", "remove_question"]
)
def test_published_collection_remains_read_only_without_grant(
    collection_manager: CollectionManager,
    owned_collection: Collection,
    linked_question: Question,
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    operation: str,
) -> None:
    collection_manager.edit(
        dev_owner.profile, owned_collection.id, status=ResourceStatus.PUBLISHED
    )
    kwargs = (
        {"question_id": linked_question.id}
        if operation in {"add_question", "remove_question"}
        else {}
    )
    if operation == "edit":
        kwargs["update"] = QuestionCollectionUpdate(title="Unauthorized")  # type: ignore

    with pytest.raises(ResourceAccessDenied, match=r"Requires .* access"):
        getattr(collection_manager, operation)(
            dev_other.profile, owned_collection.id, **kwargs
        )

    with Session(db_session.get_bind()) as persisted:
        collection = persisted.get(Collection, owned_collection.id)
        assert collection is not None
        assert collection.title == "Practice"
        assert (
            persisted.get(
                QuestionCollectionLink, (linked_question.id, owned_collection.id)
            )
            is not None
        )


@pytest.mark.usefixtures("linked_question")
def test_published_collection_requires_grant_to_list_full_question_records(
    collection_manager: CollectionManager,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    collection_manager.edit(
        dev_owner.profile, owned_collection.id, status=ResourceStatus.PUBLISHED
    )

    with pytest.raises(ResourceAccessDenied, match="Requires view access"):
        collection_manager.get_questions_in_collection(
            dev_other.profile, owned_collection.id
        )
