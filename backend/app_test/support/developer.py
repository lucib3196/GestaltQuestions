from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import pytest
from sqlmodel import Session

from app_test.factories.developer_factory import (
    MakeDeveloperProfile,
    MakeDeveloperProfileService,
)
from app_test.factories.question_factory import MakeQuestion
from app_test.factories.user_factory import MakeUser
from backend.accounts import Role, User, UserRoles
from backend.developer import DeveloperProfile
from backend.developer.profiles import DeveloperProfileService
from backend.question import Question
from backend.resources.access.access import AccessManager
from backend.resources.repository.repositories import (
    ResourceAccessRepository,
    ResourceRepository,
)

if TYPE_CHECKING:
    from backend.developer.collections import (
        CollectionSharing,
        DeveloperCollectionService,
        QuestionCollectionAccessReader,
        QuestionCollectionAccessService,
    )
    from backend.developer.questions import DeveloperQuestionService
    from backend.question.access.services.question_access_service import (
        QuestionAccessService,
    )
    from backend.question.access.services.question_sharing import QuestionSharing
    from backend.question.collections import (
        QuestionCollectionAdapter,
        QuestionCollectionService,
    )

    from backend.question.manager import QuestionManager


# Actor test data


@dataclass(frozen=True)
class DeveloperActor:
    user: User
    profile: DeveloperProfile


@dataclass(frozen=True)
class DeveloperWithQuestion(DeveloperActor):
    question: Question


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


# Collection services


@pytest.fixture
def collection_access(
    question_collection_adapter: QuestionCollectionAdapter,
    developer_profile_service: DeveloperProfileService,
) -> QuestionCollectionAccessService:
    from backend.developer.collections import QuestionCollectionAccessService

    return QuestionCollectionAccessService(
        adapter=question_collection_adapter,
        profile_service=developer_profile_service,
    )


@pytest.fixture
def developer_collection_service(
    developer_profile_service: DeveloperProfileService,
    collection_access: QuestionCollectionAccessService,
    question_collection_service: QuestionCollectionService[DeveloperProfile],
) -> DeveloperCollectionService:
    from backend.developer.collections import (
        DeveloperCollectionAuthorizer,
        DeveloperCollectionService,
    )

    return DeveloperCollectionService(
        authorizer=DeveloperCollectionAuthorizer(
            collection_access=collection_access, profile=developer_profile_service
        ),
        collections=question_collection_service,
    )


@pytest.fixture
def collection_sharing(
    collection_access: QuestionCollectionAccessService,
) -> CollectionSharing:
    from backend.developer.collections import CollectionSharing

    return CollectionSharing(access_service=collection_access)


# Question access services


@pytest.fixture
def collection_access_reader(db_session: Session) -> QuestionCollectionAccessReader:
    from backend.developer.collections import QuestionCollectionAccessReader

    return QuestionCollectionAccessReader(db_session)


@pytest.fixture
def developer_question_access(
    db_session: Session,
    developer_profile_service: DeveloperProfileService,
    collection_access_reader: QuestionCollectionAccessReader,
) -> QuestionAccessService:
    from backend.question.access.services.question_access_service import (
        QuestionAccessService,
    )

    return QuestionAccessService(
        session=db_session,
        grants=AccessManager(db_session, ResourceAccessRepository(db_session)),
        resources=ResourceRepository(db_session),
        profile_service=developer_profile_service,
        access_reader=collection_access_reader,
    )


@pytest.fixture
def developer_question_service(
    db_session: Session,
    question_manager: QuestionManager,
    developer_profile_service: DeveloperProfileService,
    developer_question_access: QuestionAccessService,
) -> DeveloperQuestionService:
    from backend.developer.questions import DeveloperQuestionService
    from backend.developer.questions.authorizer import DeveloperQuestionAuthorizer

    return DeveloperQuestionService(
        db_session,
        question_manager,
        developer_profile_service,
        authorizer=DeveloperQuestionAuthorizer(
            developer_question_access,
            developer_profile_service,
        ),
    )


@pytest.fixture
def developer_question_sharing(
    developer_question_access: QuestionAccessService,
) -> QuestionSharing:
    from backend.question.access.services.question_sharing import QuestionSharing

    return QuestionSharing(developer_question_access)
