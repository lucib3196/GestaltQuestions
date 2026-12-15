from uuid import uuid4

import pytest
from backend.api.developer.question_manager import copy_question
from fastapi import HTTPException

from app_test.support.actors import DeveloperActor


@pytest.mark.asyncio
async def test_copy_question_returns_not_implemented(dev_owner: DeveloperActor) -> None:
    with pytest.raises(HTTPException) as error:
        await copy_question(uuid4(), dev_owner.user.id)

    assert error.value.status_code == 501
