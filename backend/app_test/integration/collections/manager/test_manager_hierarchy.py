"""Cover persisted tree behavior and retain missing hierarchy API expectations."""

import pytest
from sqlmodel import Session

from app_test.factories.question_factory import MakeQuestion
from app_test.support.actors import DeveloperActor
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import (
    Collection,
    QuestionCollectionBookmark,
    QuestionCollectionCreate,
    QuestionCollectionLink,
    QuestionCollectionUpdate,
)
from backend.question import Question
from backend.resources.exceptions import ResourceAccessDenied
from backend.resources.models import Resource


@pytest.fixture
def collection_tree(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
) -> tuple[Collection, Collection, Collection]:
    """Seed parent links directly until the manager exposes hierarchy operations."""
    _, child = collection_manager.create(
        dev_owner.profile, QuestionCollectionCreate(title="Child")
    )
    _, grandchild = collection_manager.create(
        dev_owner.profile, QuestionCollectionCreate(title="Grandchild")
    )
    child.parent_id = owned_collection.id
    grandchild.parent_id = child.id
    db_session.commit()
    db_session.expire_all()
    return owned_collection, child, grandchild


def test_delete_subtree_removes_resources_links_and_bookmarks_but_keeps_questions(
    collection_manager: CollectionManager,
    db_session: Session,
    collection_tree: tuple[Collection, Collection, Collection],
    dev_owner: DeveloperActor,
    make_question: MakeQuestion,
) -> None:
    root, child, grandchild = collection_tree
    deleted_ids = [root.id, child.id, grandchild.id]
    question = make_question(dev_owner.profile)
    _, unrelated = collection_manager.create(
        dev_owner.profile, QuestionCollectionCreate(title="Unrelated")
    )
    bookmark = QuestionCollectionBookmark(
        user_id=dev_owner.user.id, collection_id=grandchild.id
    )
    db_session.add_all(
        [
            QuestionCollectionLink(
                question_id=question.id, collection_id=grandchild.id
            ),
            QuestionCollectionLink(question_id=question.id, collection_id=unrelated.id),
            bookmark,
        ]
    )
    db_session.commit()

    collection_manager.delete(dev_owner.profile, root.id)

    with Session(db_session.get_bind()) as persisted:
        for collection_id in deleted_ids:
            assert persisted.get(Collection, collection_id) is None
            assert persisted.get(Resource, collection_id) is None
        assert (
            persisted.get(QuestionCollectionLink, (question.id, grandchild.id)) is None
        )
        assert (
            persisted.get(
                QuestionCollectionBookmark, (dev_owner.user.id, grandchild.id)
            )
            is None
        )
        assert persisted.get(Collection, unrelated.id) is not None
        assert persisted.get(Resource, unrelated.id) is not None
        assert (
            persisted.get(QuestionCollectionLink, (question.id, unrelated.id))
            is not None
        )
        assert persisted.get(Question, question.id) is not None
        assert persisted.get(Resource, question.id) is not None


@pytest.mark.parametrize("foreign_index", [1, 2], ids=["child", "grandchild"])
def test_delete_refuses_foreign_owned_descendant_without_partial_deletion(
    collection_manager: CollectionManager,
    db_session: Session,
    collection_tree: tuple[Collection, Collection, Collection],
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    foreign_index: int,
) -> None:
    foreign_resource = db_session.get(Resource, collection_tree[foreign_index].id)
    assert foreign_resource is not None
    foreign_resource.owner_id = dev_other.profile.id
    db_session.commit()

    with pytest.raises(ResourceAccessDenied, match="owned by another developer"):
        collection_manager.delete(dev_owner.profile, collection_tree[0].id)

    with Session(db_session.get_bind()) as persisted:
        for collection in collection_tree:
            assert persisted.get(Collection, collection.id) is not None
            assert persisted.get(Resource, collection.id) is not None


def test_metadata_edit_preserves_existing_parent(
    collection_manager: CollectionManager,
    db_session: Session,
    collection_tree: tuple[Collection, Collection, Collection],
    dev_owner: DeveloperActor,
) -> None:
    parent, child, _ = collection_tree

    collection_manager.edit(
        dev_owner.profile, child.id, QuestionCollectionUpdate(title="Renamed child")
    )

    with Session(db_session.get_bind()) as persisted:
        updated = persisted.get(Collection, child.id)
        assert updated is not None
        assert updated.title == "Renamed child"
        assert updated.parent_id == parent.id
        assert updated.parent is not None
        assert updated.parent.id == parent.id


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Collection creation schema and manager do not yet support parent_id",
)
def test_create_child_sets_parent_and_back_reference(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
) -> None:
    _, child = collection_manager.create(
        dev_owner.profile,
        QuestionCollectionCreate(title="Child", parent_id=owned_collection.id),
    )

    with Session(db_session.get_bind()) as persisted:
        stored = persisted.get(Collection, child.id)
        parent = persisted.get(Collection, owned_collection.id)
        assert stored is not None
        assert parent is not None
        assert stored.parent_id == parent.id
        assert stored.parent is not None
        assert stored.parent.id == parent.id
        assert [collection.id for collection in parent.children] == [child.id]


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Collection updates do not yet support moving a collection to a parent",
)
def test_edit_moves_collection_under_parent(
    collection_manager: CollectionManager,
    db_session: Session,
    owned_collection: Collection,
    dev_owner: DeveloperActor,
) -> None:
    _, child = collection_manager.create(
        dev_owner.profile, QuestionCollectionCreate(title="Child")
    )

    collection_manager.edit(
        dev_owner.profile,
        child.id,
        QuestionCollectionUpdate(parent_id=owned_collection.id),
    )

    with Session(db_session.get_bind()) as persisted:
        stored = persisted.get(Collection, child.id)
        assert stored is not None
        assert stored.parent_id == owned_collection.id


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Collection updates do not yet support detaching an existing parent",
)
def test_edit_can_remove_parent(
    collection_manager: CollectionManager,
    db_session: Session,
    collection_tree: tuple[Collection, Collection, Collection],
    dev_owner: DeveloperActor,
) -> None:
    _, child, _ = collection_tree

    collection_manager.edit(
        dev_owner.profile, child.id, QuestionCollectionUpdate(parent_id=None)
    )

    with Session(db_session.get_bind()) as persisted:
        stored = persisted.get(Collection, child.id)
        assert stored is not None
        assert stored.parent_id is None
        assert stored.parent is None


@pytest.mark.xfail(
    strict=True,
    raises=pytest.fail.Exception,
    reason="Creating a child under another owner's collection is not yet validated",
)
def test_create_child_rejects_parent_owned_by_another_developer(
    collection_manager: CollectionManager,
    owned_collection: Collection,
    dev_other: DeveloperActor,
) -> None:
    with pytest.raises(ResourceAccessDenied):
        collection_manager.create(
            dev_other.profile,
            QuestionCollectionCreate(
                title="Foreign child", parent_id=owned_collection.id
            ),
        )
