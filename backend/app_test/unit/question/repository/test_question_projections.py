from uuid import uuid4

import pytest

from app_test.factories.developer_factory import MakeDeveloperProfile
from app_test.factories.question_factory import MakeQuestion
from app_test.factories.user_factory import MakeUser
from app_test.support.developer import DeveloperActor
from backend.accounts import Role, UserRoles, ValidInstitutions
from backend.question import QuestionNotFound, QuestionRepository
from backend.resources.models import ResourceStatus
from backend.utils import convert_uuid


@pytest.fixture
def owner(
    make_user: MakeUser, make_developer_profile: MakeDeveloperProfile
) -> DeveloperActor:
    user = make_user(
        email="dev1@gmail.com",
        roles=[Role(name=UserRoles.DEVELOPER.value)],
        institution=ValidInstitutions.UCR,
    )
    profile = make_developer_profile(user)
    return DeveloperActor(user=user, profile=profile)


def test_to_info_includes_expected_fields(
    question_repository: QuestionRepository,
    make_question: MakeQuestion,
) -> None:
    question = make_question(title="Reader Question")

    data = question_repository.to_info(convert_uuid(question.id))

    assert data.id == question.id
    assert data.title == "Reader Question"
    assert data.topic == ["math"]
    assert data.qType == ["mc"]
    assert data.createdBy == ""
    assert data.institution == ""
    assert data.codelang == []


def test_to_info_includes_owner_fields(
    question_repository: QuestionRepository,
    make_question: MakeQuestion,
    owner: DeveloperActor,
) -> None:
    question = make_question(owner.profile, title="Owned Reader Question")

    data = question_repository.to_info(convert_uuid(question.id))

    assert data.id == question.id
    assert data.title == "Owned Reader Question"
    assert data.createdBy == "dev1@gmail.com"
    assert data.institution == ValidInstitutions.UCR


def test_to_read_includes_relationship_names(
    question_repository: QuestionRepository,
    make_question: MakeQuestion,
) -> None:
    question = make_question(title="Projected Question")

    data = question_repository.to_read(convert_uuid(question.id))

    assert data.id == question.id
    assert data.title == question.title
    assert data.topics == ["math"]
    assert data.qType == ["mc"]


@pytest.mark.parametrize("method", ["to_info", "to_read", "get_relationships"])
def test_projection_raises_not_found_for_missing_id(
    question_repository: QuestionRepository, method: str
) -> None:
    missing_id = uuid4()

    with pytest.raises(QuestionNotFound, match=str(missing_id)):
        getattr(question_repository, method)(missing_id)



@pytest.mark.parametrize("status", list(ResourceStatus))
def test_to_read_includes_resource_metadata(
    question_repository: QuestionRepository,
    make_question: MakeQuestion,
    owner: DeveloperActor,
    status: ResourceStatus,
) -> None:
    """Read projections obtain status and ownership from the associated resource."""
    question = make_question(
        owner.profile,
        status=status,
        storage_path="questions/example/",
        isAdaptive=True,
        ai_generated=True,
    )
    data = question_repository.to_read(question.id)
    assert data.status is status
    assert data.created_by_id == owner.profile.id
    assert data.storage_path == "questions/example/"
    assert data.storage_type == question.storage_type
    assert data.isAdaptive is True
    assert data.ai_generated is True


def test_to_info_preserves_requested_languages_and_multiple_relationships(
    question_repository: QuestionRepository,
    make_question: MakeQuestion,
) -> None:
    """Export metadata includes the requested languages and taxonomy names."""
    question = make_question(topics=["math", "physics"], qType=["mc", "num"])
    data = question_repository.to_info(question.id, codelang=("python", "javascript"))
    assert data.codelang == ["python", "javascript"]
    assert set(data.topic) == {"math", "physics"}
    assert set(data.qType) == {"mc", "num"}
