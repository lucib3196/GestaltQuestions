"""Verify inherited collection permissions through QuestionManager."""

from uuid import UUID

import pytest
from sqlmodel import Session, select

from app_test.integration.question.manager.manager_helpers import (
    ALLOWED_OPERATIONS,
    OPERATIONS,
    assert_success,
    capture_state,
    forbid_storage_access,
    run_operation,
)
from app_test.support.actors import DeveloperActor
from backend.collections.manager.manager import CollectionManager
from backend.collections.models import QuestionCollectionCreate
from backend.developer.model import DeveloperProfile
from backend.question import Question
from backend.question.manager import QuestionManager
from backend.resources import (
    AccessLevel,
    Resource,
    ResourceAccess,
    ResourceGrantManager,
    ResourceStatus,
)
from backend.resources.exceptions import ResourceAccessDenied


def share_collection(
    collections: CollectionManager,
    grants: ResourceGrantManager[DeveloperProfile],
    owner: DeveloperProfile,
    recipient: DeveloperProfile,
    question_id: UUID,
    level: AccessLevel,
) -> UUID:
    """Link a question and share its collection using separate public operations."""
    _, collection = collections.create(
        owner, QuestionCollectionCreate(title="Shared collection")
    )
    collections.add_question(owner, collection.id, question_id)
    grants.upsert(owner, recipient, collection.id, level)
    return collection.id


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", OPERATIONS)
@pytest.mark.parametrize(
    ("level", "expected_level"),
    [
        (AccessLevel.VIEW, AccessLevel.VIEW),
        (AccessLevel.EDIT, AccessLevel.EDIT),
        (AccessLevel.FULL, AccessLevel.EDIT),
    ],
)
async def test_collection_grant_cascades_without_question_grant_rows(
    question_manager: QuestionManager,
    collection_manager: CollectionManager,
    resource_grants: ResourceGrantManager[DeveloperProfile],
    db_session: Session,
    managed_question: tuple[Resource, Question],
    manager_actor: DeveloperProfile,
    dev_other: DeveloperActor,
    operation: str,
    level: AccessLevel,
    expected_level: AccessLevel,
) -> None:
    """Resolve collection permissions dynamically for each linked question."""
    _, question = managed_question
    question_id, storage_path = question.id, question.storage_path
    assert storage_path is not None
    share_collection(
        collection_manager,
        resource_grants,
        manager_actor,
        dev_other.profile,
        question_id,
        level,
    )
    before = await capture_state(
        question_manager, db_session, manager_actor, question_id
    )
    if operation in ALLOWED_OPERATIONS[expected_level]:
        result = await run_operation(
            question_manager, operation, dev_other.profile, question_id
        )
        await assert_success(
            question_manager,
            db_session,
            manager_actor,
            question_id,
            storage_path,
            operation,
            result,
        )
    else:
        with pytest.raises(ResourceAccessDenied):
            await run_operation(
                question_manager, operation, dev_other.profile, question_id
            )
        assert (
            await capture_state(
                question_manager, db_session, manager_actor, question_id
            )
            == before
        )
    with Session(db_session.get_bind()) as persisted:
        assert (
            persisted.exec(
                select(ResourceAccess).where(ResourceAccess.resource_id == question_id)
            ).all()
            == []
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["revoke", "unlink"])
async def test_removing_collection_access_preserves_direct_question_access(
    question_manager: QuestionManager,
    collection_manager: CollectionManager,
    resource_grants: ResourceGrantManager[DeveloperProfile],
    managed_question: tuple[Resource, Question],
    manager_actor: DeveloperProfile,
    dev_other: DeveloperActor,
    change: str,
) -> None:
    """Removing inherited EDIT retains an independent direct VIEW grant."""
    _, question = managed_question
    question_id = question.id
    resource_grants.upsert(
        manager_actor, dev_other.profile, question_id, AccessLevel.VIEW
    )
    collection_id = share_collection(
        collection_manager,
        resource_grants,
        manager_actor,
        dev_other.profile,
        question_id,
        AccessLevel.EDIT,
    )
    await run_operation(question_manager, "edit", dev_other.profile, question_id)
    if change == "revoke":
        resource_grants.revoke_if_present(
            manager_actor, dev_other.profile, collection_id
        )
    else:
        collection_manager.remove_question(manager_actor, collection_id, question_id)
    assert question_manager.get(dev_other.profile, question_id)[1].id == question_id
    with pytest.raises(ResourceAccessDenied):
        await run_operation(question_manager, "edit", dev_other.profile, question_id)


@pytest.mark.asyncio
async def test_published_collection_does_not_publish_a_linked_draft(
    question_manager: QuestionManager,
    collection_manager: CollectionManager,
    managed_question: tuple[Resource, Question],
    manager_actor: DeveloperProfile,
    dev_other: DeveloperActor,
) -> None:
    """A public wrapper alone grants no access to its unpublished question."""
    _, question = managed_question
    question_id = question.id
    _, collection = collection_manager.create(
        manager_actor, QuestionCollectionCreate(title="Published wrapper")
    )
    collection_manager.add_question(manager_actor, collection.id, question_id)
    collection_manager.edit(
        manager_actor, collection.id, status=ResourceStatus.PUBLISHED
    )
    assert (
        question_manager.get(manager_actor, question_id)[0].status
        == ResourceStatus.DRAFT
    )
    with pytest.raises(ResourceAccessDenied):
        question_manager.get(dev_other.profile, question_id)
    with pytest.raises(ResourceAccessDenied):
        question_manager.get(None, question_id)


@pytest.mark.asyncio
@pytest.mark.parametrize("direct_level", [AccessLevel.VIEW, AccessLevel.FULL])
async def test_direct_and_collection_access_preserve_the_strongest_permission(
    question_manager: QuestionManager,
    collection_manager: CollectionManager,
    resource_grants: ResourceGrantManager[DeveloperProfile],
    managed_question: tuple[Resource, Question],
    manager_actor: DeveloperProfile,
    dev_other: DeveloperActor,
    direct_level: AccessLevel,
) -> None:
    """A weaker direct or inherited grant must not downgrade stronger access."""
    _, question = managed_question
    question_id = question.id
    resource_grants.upsert(manager_actor, dev_other.profile, question_id, direct_level)
    share_collection(
        collection_manager,
        resource_grants,
        manager_actor,
        dev_other.profile,
        question_id,
        AccessLevel.EDIT,
    )
    await run_operation(question_manager, "edit", dev_other.profile, question_id)
    if direct_level == AccessLevel.FULL:
        question_manager.delete(dev_other.profile, question_id)
    else:
        with pytest.raises(ResourceAccessDenied):
            question_manager.delete(dev_other.profile, question_id)


@pytest.mark.asyncio
async def test_access_uses_the_strongest_remaining_collection_grant(
    question_manager: QuestionManager,
    collection_manager: CollectionManager,
    resource_grants: ResourceGrantManager[DeveloperProfile],
    managed_question: tuple[Resource, Question],
    manager_actor: DeveloperProfile,
    dev_other: DeveloperActor,
) -> None:
    """Removing a stronger collection grant falls back to another collection's VIEW."""
    _, question = managed_question
    question_id = question.id
    share_collection(
        collection_manager,
        resource_grants,
        manager_actor,
        dev_other.profile,
        question_id,
        AccessLevel.VIEW,
    )
    editable = share_collection(
        collection_manager,
        resource_grants,
        manager_actor,
        dev_other.profile,
        question_id,
        AccessLevel.EDIT,
    )
    await run_operation(question_manager, "edit", dev_other.profile, question_id)
    resource_grants.revoke_if_present(manager_actor, dev_other.profile, editable)
    assert question_manager.get(dev_other.profile, question_id)[1].id == question_id
    with pytest.raises(ResourceAccessDenied):
        await run_operation(question_manager, "edit", dev_other.profile, question_id)


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", OPERATIONS)
async def test_collection_owner_can_edit_contributed_question(
    question_manager: QuestionManager,
    collection_manager: CollectionManager,
    resource_grants: ResourceGrantManager[DeveloperProfile],
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    managed_question: tuple[Resource, Question],
    manager_actor: DeveloperProfile,
    dev_other: DeveloperActor,
    operation: str,
) -> None:
    """Collection ownership supplies EDIT without changing question ownership."""
    _, question = managed_question
    question_id, storage_path = question.id, question.storage_path
    assert storage_path is not None
    _, collection = collection_manager.create(
        dev_other.profile, QuestionCollectionCreate(title="Another owner's collection")
    )
    resource_grants.upsert(
        dev_other.profile, manager_actor, collection.id, AccessLevel.EDIT
    )
    collection_manager.add_question(manager_actor, collection.id, question_id)
    before = await capture_state(
        question_manager, db_session, manager_actor, question_id
    )

    if operation in ALLOWED_OPERATIONS[AccessLevel.EDIT]:
        result = await run_operation(
            question_manager, operation, dev_other.profile, question_id
        )
        await assert_success(
            question_manager,
            db_session,
            manager_actor,
            question_id,
            storage_path,
            operation,
            result,
        )
    else:
        with (
            forbid_storage_access(question_manager, monkeypatch),
            pytest.raises(ResourceAccessDenied),
        ):
            await run_operation(
                question_manager, operation, dev_other.profile, question_id
            )
        assert (
            await capture_state(
                question_manager, db_session, manager_actor, question_id
            )
            == before
        )
    with Session(db_session.get_bind()) as persisted:
        saved = persisted.get(Resource, question_id)
        assert saved is not None
        assert saved.owner_id == manager_actor.id
        assert (
            persisted.exec(
                select(ResourceAccess).where(ResourceAccess.resource_id == question_id)
            ).all()
            == []
        )


@pytest.mark.asyncio
async def test_unrelated_collection_grant_does_not_allow_question_reads(
    question_manager: QuestionManager,
    collection_manager: CollectionManager,
    resource_grants: ResourceGrantManager[DeveloperProfile],
    monkeypatch: pytest.MonkeyPatch,
    managed_question: tuple[Resource, Question],
    manager_actor: DeveloperProfile,
    dev_other: DeveloperActor,
) -> None:
    """A grant on an unlinked collection cannot reveal a private question."""
    _, question = managed_question
    _, unrelated = collection_manager.create(
        manager_actor, QuestionCollectionCreate(title="Unrelated collection")
    )
    resource_grants.upsert(
        manager_actor, dev_other.profile, unrelated.id, AccessLevel.FULL
    )
    with pytest.raises(ResourceAccessDenied):
        question_manager.get(dev_other.profile, question.id)
    with (
        forbid_storage_access(question_manager, monkeypatch),
        pytest.raises(ResourceAccessDenied),
    ):
        await question_manager.read_all_files(dev_other.profile, question.id)


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["revoke", "unlink"])
async def test_removing_the_only_collection_access_denies_private_question_reads(
    question_manager: QuestionManager,
    collection_manager: CollectionManager,
    resource_grants: ResourceGrantManager[DeveloperProfile],
    managed_question: tuple[Resource, Question],
    manager_actor: DeveloperProfile,
    dev_other: DeveloperActor,
    change: str,
) -> None:
    """An existing manager stops granting inherited access after its source is removed."""
    _, question = managed_question
    collection_id = share_collection(
        collection_manager,
        resource_grants,
        manager_actor,
        dev_other.profile,
        question.id,
        AccessLevel.EDIT,
    )
    assert question_manager.get(dev_other.profile, question.id)[1].id == question.id
    if change == "revoke":
        resource_grants.revoke_if_present(
            manager_actor, dev_other.profile, collection_id
        )
    else:
        collection_manager.remove_question(manager_actor, collection_id, question.id)
    with pytest.raises(ResourceAccessDenied):
        question_manager.get(dev_other.profile, question.id)
    with pytest.raises(ResourceAccessDenied):
        await question_manager.read_file(
            dev_other.profile, question.id, "question.html"
        )
