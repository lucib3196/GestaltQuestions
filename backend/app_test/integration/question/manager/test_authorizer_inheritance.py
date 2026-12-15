from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

import pytest

from app_test.factories.question_factory import MakeQuestion
from app_test.support.actors import DeveloperActor
from backend.authorization import AccessLevel
from backend.question import Question

if TYPE_CHECKING:
    from backend.developer.collections import (
        CollectionSharing,
        DeveloperCollectionService,
    )

    from backend.collections.models import Collection


SHAREABLE_ACCESS_LEVELS = [
    AccessLevel.VIEW,
    AccessLevel.EDIT,
    AccessLevel.FULL,
]


@dataclass(frozen=True)
class SharedCollectionQuestion:
    owner: DeveloperActor
    target: DeveloperActor
    collection: Collection
    question: Question


class MakeSharedCollectionQuestion(Protocol):
    async def __call__(
        self,
        *,
        owner: DeveloperActor | None = None,
        target: DeveloperActor | None = None,
        level: AccessLevel = AccessLevel.VIEW,
        collection_title: str = "SharedCollection",
        question_title: str = "SharedQuestion",
    ) -> SharedCollectionQuestion: ...


@pytest.fixture
def make_shared_collection_question(
    developer_collection_service: DeveloperCollectionService,
    collection_sharing: CollectionSharing,
    dev_owner: DeveloperActor,
    dev_other: DeveloperActor,
    make_question: MakeQuestion,
) -> MakeSharedCollectionQuestion:
    async def make(
        *,
        owner: DeveloperActor | None = None,
        target: DeveloperActor | None = None,
        level: AccessLevel = AccessLevel.VIEW,
        collection_title: str = "SharedCollection",
        question_title: str = "SharedQuestion",
    ) -> SharedCollectionQuestion:
        resolved_owner = owner or dev_owner
        resolved_target = target or dev_other

        collection = await developer_collection_service.create_collection(
            resolved_owner.user.id,
            title=collection_title,
        )
        question = make_question(resolved_owner.profile, title=question_title)

        await developer_collection_service.add_question(
            resolved_owner.user.id,
            collection.id,
            question.id,
        )

        await collection_sharing.share_with_user(
            resolved_owner.user.id,
            resolved_target.user.id,
            collection.id,
            level,
        )
        return SharedCollectionQuestion(
            owner=resolved_owner,
            target=resolved_target,
            collection=collection,
            question=question,
        )

    return make


@pytest.mark.asyncio
@pytest.mark.parametrize("level", SHAREABLE_ACCESS_LEVELS)
async def test_question_access_inherits_shared_collection(
    make_shared_collection_question, developer_question_access, level
) -> None:
    shared = await make_shared_collection_question(level=level)
    target_user = shared.target.profile
    question = shared.question

    access = await developer_question_access.retrieve_access(
        target_user,
        shared.question,
    )

    assert access is not None
    assert access.question_id == question.id
    assert access.developer_id == target_user.id
    assert access.access_level == level


# @pytest.mark.asyncio
# async def test_inherited_access_level(
#     developer_collection_service,
#     collection_sharing,
#     make_question,
#     dev_owner,
#     dev_other,
#     developer_question_access,
# ):
#     collection = await developer_collection_service.create_collection(
#         dev_owner.user, title="SharedCollection"
#     )
#     question1 = make_question(dev_owner.profile, title="Question1")
#     question2 = make_question(dev_owner.profile, title="Question2")
#     await developer_collection_service.add_question(
#         dev_owner.user, collection.id, question1
#     )
#     await collection_sharing.share_with_user(
#         dev_owner.profile, dev_other.profile, collection, "view"
#     )
#     access = await developer_question_access.retrieve_access(
#         dev_other.profile, question1
#     )
#     print("Access", access)
#     access2 = await developer_question_access.retrieve_access(
#         dev_other.profile, question2
#     )
#     print("Access", access2)
