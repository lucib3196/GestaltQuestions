from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from sqlmodel import Session

from app_test.factories.question_factory import MakeQuestion
from app_test.support.actors import DeveloperActor
from backend.collections.models import Collection, QuestionCollectionLink
from backend.collections.repository.collections import CollectionRepository
from backend.resources import Resource, ResourceStatus, ResourceType


@pytest.fixture
def collection_factory(db_session: Session) -> Callable[..., Collection]:
    """Persist a collection with its required resource record."""

    def make(
        *,
        title: str = "Collection",
        description: str | None = None,
        owner_id: UUID | None = None,
        status: ResourceStatus = ResourceStatus.DRAFT,
        parent_id: UUID | None = None,
        created_at: datetime | None = None,
    ) -> Collection:
        resource = Resource(
            type=ResourceType.COLLECTION, owner_id=owner_id, status=status
        )
        if created_at is not None:
            resource.created_at = created_at
        db_session.add(resource)
        db_session.flush()
        collection = Collection(
            id=resource.id, title=title, description=description, parent_id=parent_id
        )
        db_session.add(collection)
        db_session.commit()
        db_session.refresh(collection)
        return collection

    return make


def test_get_returns_collection_by_id(
    collection_repo: CollectionRepository, collection_factory: Callable[..., Collection]
) -> None:
    collection = collection_factory(title="Repository Collection")

    result = collection_repo.get(collection.id)

    assert result is not None
    assert result.id == collection.id
    assert result.title == "Repository Collection"


def test_get_returns_none_for_missing_collection(
    collection_repo: CollectionRepository,
) -> None:
    assert collection_repo.get(uuid4()) is None


def test_search_owned_collections_includes_all_statuses_and_excludes_other_owners(
    collection_repo: CollectionRepository,
    collection_factory: Callable[..., Collection],
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    owned = [
        collection_factory(owner_id=dev_owner.profile.id, status=status)
        for status in ResourceStatus
    ]
    collection_factory(owner_id=dev_other.profile.id, status=ResourceStatus.PUBLISHED)
    collection_factory(status=ResourceStatus.PUBLISHED)

    results = collection_repo.search(
        owner_id=dev_owner.profile.id,
        collection_id=None,
        title=None,
        offset=0,
        limit=20,
    )

    assert {collection.id for _, collection in results} == {c.id for c in owned}
    assert all(resource.owner_id == dev_owner.profile.id for resource, _ in results)
    assert all(resource.id == collection.id for resource, collection in results)


def test_search_public_catalog_returns_only_published_collections(
    collection_repo: CollectionRepository,
    collection_factory: Callable[..., Collection],
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    published = [
        collection_factory(owner_id=owner_id, status=ResourceStatus.PUBLISHED)
        for owner_id in (dev_owner.profile.id, dev_other.profile.id, None)
    ]
    collection_factory(owner_id=dev_owner.profile.id, status=ResourceStatus.DRAFT)
    collection_factory(owner_id=dev_other.profile.id, status=ResourceStatus.ARCHIVED)

    results = collection_repo.search(
        owner_id=None, collection_id=None, title=None, offset=0, limit=20
    )

    assert {collection.id for _, collection in results} == {c.id for c in published}
    assert all(resource.status == ResourceStatus.PUBLISHED for resource, _ in results)


@pytest.mark.parametrize(
    ("query", "expected_titles"),
    [
        ("bEaM", {"Beam design"}),
        ("sTeEl", {"Beam design"}),
        ("missing", set()),
        (None, {"Beam design", "Fluid flow"}),
        ("", {"Beam design", "Fluid flow"}),
    ],
)
def test_search_matches_title_or_description_case_insensitively(
    collection_repo: CollectionRepository,
    collection_factory: Callable[..., Collection],
    query: str | None,
    expected_titles: set[str],
) -> None:
    collection_factory(
        title="Beam design",
        description="Steel structures",
        status=ResourceStatus.PUBLISHED,
    )
    collection_factory(title="Fluid flow", status=ResourceStatus.PUBLISHED)

    results = collection_repo.search(
        owner_id=None, collection_id=None, title=query, offset=0, limit=20
    )

    assert {collection.title for _, collection in results} == expected_titles


@pytest.mark.parametrize("exists", [True, False])
def test_search_filters_by_collection_id(
    collection_repo: CollectionRepository,
    collection_factory: Callable[..., Collection],
    exists: bool,
) -> None:
    collection = collection_factory(status=ResourceStatus.PUBLISHED)
    collection_factory(status=ResourceStatus.PUBLISHED)
    requested_id = collection.id if exists else uuid4()

    results = collection_repo.search(
        owner_id=None, collection_id=requested_id, title=None, offset=0, limit=20
    )

    assert [item.id for _, item in results] == ([collection.id] if exists else [])


def test_search_id_filter_preserves_visibility_and_title_filters(
    collection_repo: CollectionRepository,
    collection_factory: Callable[..., Collection],
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    private = collection_factory(owner_id=dev_other.profile.id, title="Beam")
    published = collection_factory(title="Beam", status=ResourceStatus.PUBLISHED)

    assert (
        collection_repo.search(
            owner_id=None, collection_id=private.id, title=None, offset=0, limit=20
        )
        == []
    )
    assert (
        collection_repo.search(
            owner_id=dev_owner.profile.id,
            collection_id=private.id,
            title=None,
            offset=0,
            limit=20,
        )
        == []
    )
    assert (
        collection_repo.search(
            owner_id=None, collection_id=published.id, title="Fluid", offset=0, limit=20
        )
        == []
    )


def test_search_orders_by_newest_then_id_before_pagination(
    collection_repo: CollectionRepository, collection_factory: Callable[..., Collection]
) -> None:
    oldest = collection_factory(
        status=ResourceStatus.PUBLISHED, created_at=datetime(2026, 1, 1, tzinfo=UTC)
    )
    tied = [
        collection_factory(
            status=ResourceStatus.PUBLISHED, created_at=datetime(2026, 1, 2, tzinfo=UTC)
        )
        for _ in range(2)
    ]
    newest = collection_factory(
        status=ResourceStatus.PUBLISHED, created_at=datetime(2026, 1, 3, tzinfo=UTC)
    )
    expected = [newest.id, *sorted(c.id for c in tied), oldest.id]

    full = collection_repo.search(
        owner_id=None, collection_id=None, title=None, offset=0, limit=20
    )
    page = collection_repo.search(
        owner_id=None, collection_id=None, title=None, offset=1, limit=2
    )

    assert [collection.id for _, collection in full] == expected
    assert [collection.id for _, collection in page] == expected[1:3]
    assert (
        collection_repo.search(
            owner_id=None, collection_id=None, title=None, offset=4, limit=2
        )
        == []
    )


def test_list_owned_question_collections_filters_owner_and_question_and_sorts(
    db_session: Session,
    collection_repo: CollectionRepository,
    collection_factory: Callable[..., Collection],
    make_question: MakeQuestion,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
) -> None:
    question = make_question()
    other_question = make_question()
    owned = [
        collection_factory(title=title, owner_id=dev_owner.profile.id)
        for title in ("Z collection", "A collection", "A collection")
    ]
    other_owner = collection_factory(owner_id=dev_other.profile.id)
    unrelated = collection_factory(owner_id=dev_owner.profile.id)
    db_session.add_all(
        [
            QuestionCollectionLink(collection_id=c.id, question_id=question.id)
            for c in [*owned, other_owner]
        ]
        + [
            QuestionCollectionLink(
                collection_id=unrelated.id, question_id=other_question.id
            )
        ]
    )
    db_session.commit()

    results = collection_repo.list_owned_question_collections(
        dev_owner.profile.id, question.id
    )

    expected = sorted(owned, key=lambda c: (c.title, c.id))
    assert [collection.id for collection in results] == [c.id for c in expected]
    assert (
        collection_repo.list_owned_question_collections(dev_owner.profile.id, uuid4())
        == []
    )


def test_add_question_persists_membership_when_caller_commits(
    db_session: Session,
    collection_repo: CollectionRepository,
    collection_factory: Callable[..., Collection],
    make_question: MakeQuestion,
) -> None:
    collection = collection_factory()
    question = make_question()

    link = collection_repo.add_question(collection.id, question.id)
    assert link.collection_id == collection.id
    assert link.question_id == question.id
    db_session.commit()
    db_session.expunge_all()

    assert (
        db_session.get(QuestionCollectionLink, (question.id, collection.id)) is not None
    )


@pytest.mark.parametrize(
    ("same_collection", "same_question"), [(True, True), (False, True), (True, False)]
)
def test_get_question_link_matches_both_ids(
    db_session: Session,
    collection_repo: CollectionRepository,
    collection_factory: Callable[..., Collection],
    make_question: MakeQuestion,
    same_collection: bool,
    same_question: bool,
) -> None:
    collection = collection_factory()
    question = make_question()
    db_session.add(
        QuestionCollectionLink(collection_id=collection.id, question_id=question.id)
    )
    db_session.commit()
    db_session.expunge_all()

    result = collection_repo.get_question_link(
        collection.id if same_collection else uuid4(),
        question.id if same_question else uuid4(),
    )

    if same_collection and same_question:
        assert result is not None
        assert result.collection_id == collection.id
        assert result.question_id == question.id
    else:
        assert result is None


def test_membership_queries_return_only_questions_in_requested_collection(
    db_session: Session,
    dev_owner: DeveloperActor,
    collection_repo: CollectionRepository,
    collection_factory: Callable[..., Collection],
    make_question: MakeQuestion,
) -> None:
    collection = collection_factory()
    other_collection = collection_factory()
    actor = dev_owner.profile
    linked = [
        make_question(actor, title=title) for title in ("Question 1", "Question 2")
    ]
    unrelated = make_question(actor, title="Unrelated question")
    hidden = make_question(title="Hidden draft")
    db_session.add_all(
        [
            QuestionCollectionLink(collection_id=collection.id, question_id=q.id)
            for q in linked
        ]
        + [
            QuestionCollectionLink(collection_id=collection.id, question_id=hidden.id),
            QuestionCollectionLink(
                collection_id=other_collection.id, question_id=unrelated.id
            ),
        ]
    )
    db_session.commit()

    questions = collection_repo.get_questions_in_collection(collection.id, actor.id)
    question_ids = collection_repo.list_question_ids(collection.id, actor.id)

    assert len(questions) == len(question_ids) == 2
    assert {q.id for q in questions} == {q.id for q in linked}
    assert set(question_ids) == {q.id for q in linked}


@pytest.mark.parametrize("exists", [True, False])
def test_membership_queries_return_empty_for_collection_without_links(
    collection_repo: CollectionRepository,
    collection_factory: Callable[..., Collection],
    exists: bool,
) -> None:
    collection_id = collection_factory().id if exists else uuid4()

    assert collection_repo.get_questions_in_collection(collection_id, uuid4()) == []
    assert collection_repo.list_question_ids(collection_id, None) == []


def test_remove_question_deletes_only_requested_membership(
    db_session: Session,
    collection_repo: CollectionRepository,
    collection_factory: Callable[..., Collection],
    make_question: MakeQuestion,
) -> None:
    collection = collection_factory()
    other_collection = collection_factory()
    question = make_question()
    other_question = make_question()
    keys = [
        (question.id, collection.id),
        (question.id, other_collection.id),
        (other_question.id, collection.id),
    ]
    db_session.add_all(
        [
            QuestionCollectionLink(question_id=qid, collection_id=cid)
            for qid, cid in keys
        ]
    )
    db_session.commit()

    assert collection_repo.remove_question(collection.id, question.id) is True
    db_session.commit()
    db_session.expunge_all()

    assert db_session.get(QuestionCollectionLink, keys[0]) is None
    assert all(
        db_session.get(QuestionCollectionLink, key) is not None for key in keys[1:]
    )
    assert collection_repo.remove_question(collection.id, question.id) is False


@pytest.mark.parametrize("operation", ["add", "remove"])
def test_membership_changes_can_be_rolled_back_by_caller(
    db_session: Session,
    collection_repo: CollectionRepository,
    collection_factory: Callable[..., Collection],
    make_question: MakeQuestion,
    operation: str,
) -> None:
    collection = collection_factory()
    question = make_question()
    if operation == "remove":
        db_session.add(
            QuestionCollectionLink(collection_id=collection.id, question_id=question.id)
        )
        db_session.commit()

    if operation == "add":
        collection_repo.add_question(collection.id, question.id)
    else:
        assert collection_repo.remove_question(collection.id, question.id) is True
    db_session.flush()
    db_session.rollback()

    link = db_session.get(QuestionCollectionLink, (question.id, collection.id))
    assert (link is not None) == (operation == "remove")


@pytest.mark.parametrize("titles", [("Root",), ("Root", "Parent", "Child")])
def test_reconstruct_path_returns_root_to_leaf_titles(
    db_session: Session,
    collection_repo: CollectionRepository,
    collection_factory: Callable[..., Collection],
    titles: tuple[str, ...],
) -> None:
    parent_id = None
    for title in titles:
        collection = collection_factory(title=title, parent_id=parent_id)
        parent_id = collection.id
    db_session.expunge_all()
    leaf = collection_repo.get(parent_id)  # type: ignore
    assert leaf is not None

    assert collection_repo.reconstruct_path(leaf) == "->".join(titles)
