from uuid import uuid4

import pytest
from backend.api.developer.question_manager import copy_question
from fastapi import HTTPException

from app_test.support.actors import DeveloperActor


@pytest.fixture
def make_owned_question(developer_question_service, dev_owner, make_question_payload):
    async def make(**overrides):
        payload = make_question_payload(
            title=overrides.pop("title", "Core operations question"),
            topics=overrides.pop("topics", ["calculus"]),
            **overrides,
        )
        question = await developer_question_service.create_question(
            dev_owner.user.id,
            payload=payload.question,
            files=payload.files,
        )
        return question, payload

    return make


@pytest.mark.asyncio
async def test_copy_question_returns_not_implemented(dev_owner: DeveloperActor) -> None:
    with pytest.raises(HTTPException) as error:
        await copy_question(uuid4(), dev_owner.user.id)

    assert error.value.status_code == 501
