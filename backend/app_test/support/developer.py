from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from app_test.factories.developer_factory import (
    MakeDeveloperProfile,
    MakeDeveloperProfileService,
)
from app_test.factories.question_factory import MakeQuestion
from app_test.factories.user_factory import MakeUser
from app_test.support.actors import DeveloperActor, DeveloperWithQuestion
from backend.accounts import Role, UserRoles
from backend.developer.profiles import DeveloperProfileService

if TYPE_CHECKING:
    pass


# Actor test data


@pytest.fixture
def dev_owner(
    make_user: MakeUser,
    make_developer_profile: MakeDeveloperProfile,
) -> DeveloperActor:
    user = make_user(
        email="collection-owner@email.com",
        roles=[Role(name=UserRoles.DEVELOPER.value)],
    )
    profile = make_developer_profile(user)
    return DeveloperActor(user=user, profile=profile)


@pytest.fixture
def dev_other(
    make_user: MakeUser,
    make_developer_profile: MakeDeveloperProfile,
) -> DeveloperActor:
    user = make_user(
        email="collection-other@email.com",
        roles=[Role(name=UserRoles.DEVELOPER.value)],
    )
    profile = make_developer_profile(user)
    return DeveloperActor(user=user, profile=profile)


@pytest.fixture
def dev_owner_with_question(
    dev_owner: DeveloperActor,
    make_question: MakeQuestion,
) -> DeveloperWithQuestion:
    question = make_question(dev_owner.profile, title="Question")
    return DeveloperWithQuestion(
        user=dev_owner.user,
        profile=dev_owner.profile,
        question=question,
    )


# Developer profile services


@pytest.fixture
def developer_profile_service(
    make_developer_profile_service: MakeDeveloperProfileService,
) -> DeveloperProfileService:
    return make_developer_profile_service()
