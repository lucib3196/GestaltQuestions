"""Verify direct permissions and published access through QuestionManager."""

import pytest
from sqlmodel import Session

from app_test.integration.question.manager.manager_helpers import (
    ALLOWED_OPERATIONS,
    OPERATIONS,
    READ_OPERATIONS,
    assert_success,
    capture_state,
    forbid_storage_access,
    run_operation,
)
from app_test.support.actors import DeveloperActor
from backend.developer.model import DeveloperProfile
from backend.question import Question
from backend.question.manager import QuestionManager
from backend.question.manager.authorizer import QuestionAction, QuestionAuthorizer
from backend.resources import (
    AccessLevel,
    Resource,
    ResourceGrantManager,
    ResourceStatus,
)
from backend.resources.exceptions import ResourceAccessDenied


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", OPERATIONS)
@pytest.mark.parametrize("status", list(ResourceStatus))
@pytest.mark.parametrize("level", [None, *AccessLevel])
async def test_access_controls_question_operations(
    question_manager: QuestionManager,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    managed_question: tuple[Resource, Question],
    manager_actor: DeveloperProfile,
    dev_other: DeveloperActor,
    resource_grants: ResourceGrantManager[DeveloperProfile],
    operation: str,
    status: ResourceStatus,
    level: AccessLevel | None,
) -> None:
    """Preserve the permission matrix and prove denied operations change nothing."""
    _, question = managed_question
    question_id, storage_path = question.id, question.storage_path
    assert storage_path is not None
    question_manager.edit(manager_actor, question_id, status=status)
    actor = manager_actor if level == AccessLevel.OWNER else dev_other.profile
    if level not in {None, AccessLevel.OWNER}:
        resource_grants.upsert(manager_actor, actor, question_id, level)
    before = await capture_state(
        question_manager, db_session, manager_actor, question_id
    )
    allowed = operation in ALLOWED_OPERATIONS[level] or (
        status == ResourceStatus.PUBLISHED and operation == "get"
    )

    if allowed:
        result = await run_operation(question_manager, operation, actor, question_id)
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
            await run_operation(question_manager, operation, actor, question_id)
        assert (
            await capture_state(
                question_manager, db_session, manager_actor, question_id
            )
            == before
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", READ_OPERATIONS)
@pytest.mark.parametrize("status", list(ResourceStatus))
async def test_anonymous_question_reads_follow_question_status(
    question_manager: QuestionManager,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    managed_question: tuple[Resource, Question],
    manager_actor: DeveloperProfile,
    operation: str,
    status: ResourceStatus,
) -> None:
    """Only published details are available without a developer profile."""
    _, question = managed_question
    question_id, storage_path = question.id, question.storage_path
    assert storage_path is not None
    question_manager.edit(manager_actor, question_id, status=status)
    if status == ResourceStatus.PUBLISHED and operation == "get":
        result = await run_operation(question_manager, operation, None, question_id)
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
            await run_operation(question_manager, operation, None, question_id)


@pytest.mark.parametrize("action", [QuestionAction.COPY, QuestionAction.DOWNLOAD])
def test_published_question_requires_grant_for_source_operations(
    question_auth: QuestionAuthorizer,
    question_manager: QuestionManager,
    managed_question: tuple[Resource, Question],
    manager_actor: DeveloperProfile,
    dev_other: DeveloperActor,
    resource_grants: ResourceGrantManager[DeveloperProfile],
    action: QuestionAction,
) -> None:
    """Publication alone cannot authorize copying or the shared download action."""
    _, question = managed_question
    question_manager.edit(manager_actor, question.id, status=ResourceStatus.PUBLISHED)

    for actor in (None, dev_other.profile):
        with pytest.raises(ResourceAccessDenied):
            question_auth.require(actor, question.id, action)

    resource_grants.upsert(
        manager_actor, dev_other.profile, question.id, AccessLevel.VIEW
    )
    question_auth.require(dev_other.profile, question.id, action)


def test_unpublishing_question_removes_public_access_immediately(
    question_manager: QuestionManager,
    managed_question: tuple[Resource, Question],
    manager_actor: DeveloperProfile,
    dev_other: DeveloperActor,
) -> None:
    """Existing manager instances must use current status after unpublishing."""
    _, question = managed_question
    question_id = question.id
    question_manager.edit(manager_actor, question_id, status=ResourceStatus.PUBLISHED)
    assert question_manager.get_details(None, question_id)[1].id == question_id
    with pytest.raises(ResourceAccessDenied):
        question_manager.get(dev_other.profile, question_id)
    assert (
        question_manager.get_details(dev_other.profile, question_id)[1].id
        == question_id
    )
    question_manager.edit(manager_actor, question_id, status=ResourceStatus.DRAFT)
    with pytest.raises(ResourceAccessDenied):
        question_manager.get_details(None, question_id)
    with pytest.raises(ResourceAccessDenied):
        question_manager.get_details(dev_other.profile, question_id)
