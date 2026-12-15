"""Cover collection lifecycle, metadata, and resource boundaries."""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest
from sqlmodel import Session

from app_test.factories.question_factory import MakeQuestion
from app_test.support.actors import DeveloperActor
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import (
    Collection,
    CollectionCustomization,
    QuestionCollectionCreate,
    QuestionCollectionUpdate,
)
from backend.developer import DeveloperProfile
from backend.resources.access.access import AccessManager
from backend.resources.exceptions import ResourceNotFound
from backend.resources.models import (
    AccessLevel,
    Resource,
    ResourceAccess,
    ResourceStatus,
    ResourceType,
)


@pytest.mark.parametrize(
    "customized", [False, True], ids=["defaults", "custom-metadata"]
)
def test_create_persists_resource_and_collection(
    collection_manager: CollectionManager,
    db_session: Session,
    dev_owner: DeveloperActor,
    customized: bool,
) -> None:
    payload = QuestionCollectionCreate(title="Thermodynamics")
    if customized:
        payload.description = "Heat transfer practice"
        payload.customization = CollectionCustomization(color="#123456", icon="gear")

    resource, collection = collection_manager.create(dev_owner.profile, payload)

    with Session(db_session.get_bind()) as persisted:
        stored_resource = persisted.get(Resource, resource.id)
        stored_collection = persisted.get(Collection, collection.id)
        assert stored_resource is not None
        assert stored_collection is not None
        assert stored_resource.id == stored_collection.id
        assert stored_resource.type == ResourceType.COLLECTION
        assert stored_resource.owner_id == dev_owner.profile.id
        assert stored_resource.status == ResourceStatus.DRAFT
        assert stored_collection.title == payload.title
        assert stored_collection.description == payload.description
        assert stored_collection.customization == payload.customization.model_dump()
        assert stored_collection.parent_id is None


def test_get_returns_matching_resource_and_collection(
    collection_manager: CollectionManager,
    db_session: Session,
    dev_owner: DeveloperActor,
    owned_collection: Collection,
) -> None:
    collection_id = owned_collection.id
    db_session.expunge_all()

    resource, collection = collection_manager.get(dev_owner.profile, collection_id)

    assert resource.id == collection.id == collection_id
    assert collection.title == "Practice"
    assert resource.owner_id == dev_owner.profile.id


@pytest.mark.parametrize(
    ("changes", "title", "description", "customization"),
    [
        pytest.param(
            {"title": "Updated"},
            "Updated",
            "Original description",
            {"color": "blue", "icon": "gear", "schema_version": 1},
            id="title",
        ),
        pytest.param(
            {"description": "Updated description"},
            "Original",
            "Updated description",
            {"color": "blue", "icon": "gear", "schema_version": 1},
            id="description",
        ),
        pytest.param(
            {"description": None},
            "Original",
            None,
            {"color": "blue", "icon": "gear", "schema_version": 1},
            id="clear-description",
        ),
        pytest.param(
            {"customization": {"color": "red"}},
            "Original",
            "Original description",
            {"color": "red", "icon": None, "schema_version": 1},
            id="customization",
        ),
        pytest.param(
            {"customization": None},
            "Original",
            "Original description",
            {},
            id="clear-customization",
        ),
        pytest.param(
            {},
            "Original",
            "Original description",
            {"color": "blue", "icon": "gear", "schema_version": 1},
            id="omitted-fields",
        ),
    ],
)
def test_edit_changes_only_supplied_metadata(
    collection_manager: CollectionManager,
    db_session: Session,
    dev_owner: DeveloperActor,
    changes: dict[str, Any],
    title: str,
    description: str | None,
    customization: dict[str, Any],
) -> None:
    resource, collection = collection_manager.create(
        dev_owner.profile,
        QuestionCollectionCreate(
            title="Original",
            description="Original description",
            customization=CollectionCustomization(color="blue", icon="gear"),
        ),
    )

    updated_resource, updated = collection_manager.edit(
        dev_owner.profile, collection.id, QuestionCollectionUpdate(**changes)
    )

    assert updated.id == updated_resource.id == resource.id
    with Session(db_session.get_bind()) as persisted:
        stored = persisted.get(Collection, collection.id)
        assert stored is not None
        assert stored.title == title
        assert stored.description == description
        assert stored.customization == customization


def test_metadata_edit_advances_updated_at_and_preserves_created_at(
    collection_manager: CollectionManager,
    db_session: Session,
    dev_owner: DeveloperActor,
    owned_collection: Collection,
) -> None:
    resource = db_session.get(Resource, owned_collection.id)
    assert resource is not None
    resource.created_at = resource.updated_at = datetime(2020, 1, 1, tzinfo=UTC)
    db_session.commit()
    db_session.refresh(resource)
    created_at, updated_at = resource.created_at, resource.updated_at

    result, _ = collection_manager.edit(
        dev_owner.profile,
        owned_collection.id,
        QuestionCollectionUpdate(title="Updated"),
    )
    db_session.refresh(result)

    assert result.created_at == created_at
    assert result.updated_at > updated_at


@pytest.mark.parametrize("status", list(ResourceStatus))
def test_edit_persists_shared_resource_status(
    collection_manager: CollectionManager,
    db_session: Session,
    dev_owner: DeveloperActor,
    owned_collection: Collection,
    status: ResourceStatus,
) -> None:
    collection_manager.edit(dev_owner.profile, owned_collection.id, status=status)

    with Session(db_session.get_bind()) as persisted:
        resource = persisted.get(Resource, owned_collection.id)
        assert resource is not None
        assert resource.status == status


def test_delete_removes_resource_and_collection(
    collection_manager: CollectionManager,
    db_session: Session,
    dev_owner: DeveloperActor,
    owned_collection: Collection,
) -> None:
    collection_manager.delete(dev_owner.profile, owned_collection.id)

    with Session(db_session.get_bind()) as persisted:
        assert persisted.get(Collection, owned_collection.id) is None
        assert persisted.get(Resource, owned_collection.id) is None


def test_list_owned_resource_excludes_shared_collections_and_paginates_by_id(
    collection_manager: CollectionManager,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    owned_collection: Collection,
    access: AccessManager[DeveloperProfile],
) -> None:
    _, second = collection_manager.create(
        dev_owner.profile, QuestionCollectionCreate(title="Second")
    )
    _, shared = collection_manager.create(
        dev_other.profile, QuestionCollectionCreate(title="Shared")
    )
    access.create(dev_other.profile, dev_owner.profile, shared.id, AccessLevel.VIEW)
    expected = sorted([owned_collection.id, second.id])

    results = collection_manager.list_owned_resource(dev_owner.profile)
    page = collection_manager.list_owned_resource(dev_owner.profile, offset=1, limit=1)

    assert [collection.id for collection in results] == expected
    assert [collection.id for collection in page] == expected[1:]


@pytest.mark.parametrize(
    "operation",
    [
        "get",
        "edit",
        "delete",
        "get_questions_in_collection",
        "add_question",
        "remove_question",
    ],
)
@pytest.mark.parametrize("state", ["missing", "wrong-type", "missing-subtype"])
def test_operations_reject_missing_or_wrong_collection_resources(
    collection_manager: CollectionManager,
    db_session: Session,
    dev_owner: DeveloperActor,
    operation: str,
    state: str,
) -> None:
    resource_id = uuid4()
    if state != "missing":
        db_session.add(
            Resource(
                id=resource_id,
                owner_id=dev_owner.profile.id,
                type=ResourceType.QUESTION
                if state == "wrong-type"
                else ResourceType.COLLECTION,
            )
        )
        db_session.commit()
    kwargs = (
        {"question_id": uuid4()}
        if operation in {"add_question", "remove_question"}
        else {}
    )

    with pytest.raises(ResourceNotFound, match=str(resource_id)):
        getattr(collection_manager, operation)(dev_owner.profile, resource_id, **kwargs)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Collection status changes do not yet propagate to linked question resources",
)
@pytest.mark.parametrize(
    ("initial", "target"),
    [
        (ResourceStatus.DRAFT, ResourceStatus.PUBLISHED),
        (ResourceStatus.PUBLISHED, ResourceStatus.DRAFT),
    ],
)
def test_status_change_updates_linked_questions_only(
    collection_manager: CollectionManager,
    db_session: Session,
    dev_owner: DeveloperActor,
    owned_collection: Collection,
    make_question: MakeQuestion,
    initial: ResourceStatus,
    target: ResourceStatus,
) -> None:
    linked = make_question(dev_owner.profile, status=initial)
    unrelated = make_question(dev_owner.profile, status=ResourceStatus.ARCHIVED)
    collection_manager.add_question(dev_owner.profile, owned_collection.id, linked.id)

    collection_manager.edit(dev_owner.profile, owned_collection.id, status=target)

    with Session(db_session.get_bind()) as persisted:
        linked_resource = persisted.get(Resource, linked.id)
        unrelated_resource = persisted.get(Resource, unrelated.id)
        assert linked_resource is not None
        assert unrelated_resource is not None
        assert unrelated_resource.status == ResourceStatus.ARCHIVED
        assert linked_resource.status == target


def test_delete_also_removes_direct_access_grants(
    collection_manager: CollectionManager,
    db_session: Session,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    owned_collection: Collection,
    access: AccessManager[DeveloperProfile],
) -> None:
    grant = access.create(
        dev_owner.profile, dev_other.profile, owned_collection.id, AccessLevel.VIEW
    )

    collection_manager.delete(dev_owner.profile, owned_collection.id)

    with Session(db_session.get_bind()) as persisted:
        assert persisted.get(Resource, owned_collection.id) is None
        assert persisted.get(Collection, owned_collection.id) is None
        assert persisted.get(ResourceAccess, grant.id) is None
