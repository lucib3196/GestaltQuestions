"""Distinguish invalid resources from valid questions through manager calls."""

from uuid import uuid4

import pytest
from sqlmodel import Session

from app_test.integration.question.manager.manager_helpers import (
    OPERATIONS,
    run_operation,
)
from backend.developer.model import DeveloperProfile
from backend.question.manager import QuestionManager
from backend.resources import Resource, ResourceType
from backend.resources.exceptions import ResourceNotFound


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", OPERATIONS)
@pytest.mark.parametrize("state", ["missing", "wrong-type", "missing-subtype"])
async def test_operations_reject_invalid_question_resources(
    question_manager: QuestionManager,
    db_session: Session,
    manager_actor: DeveloperProfile,
    operation: str,
    state: str,
) -> None:
    """Every existing-question operation validates both shared and subtype rows."""
    question_id = uuid4()
    if state != "missing":
        db_session.add(
            Resource(
                id=question_id,
                owner_id=manager_actor.id,
                type=ResourceType.COLLECTION
                if state == "wrong-type"
                else ResourceType.QUESTION,
            )
        )
        db_session.commit()
    with pytest.raises(ResourceNotFound, match=str(question_id)):
        await run_operation(question_manager, operation, manager_actor, question_id)
