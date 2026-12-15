import pytest

from app_test.support.api_users import assert_user_matches_payload, create_user_via_api
from backend.accounts import UserRoles, ValidInstitutions


@pytest.mark.parametrize(
    "institution",
    [ValidInstitutions.CPP, ValidInstitutions.NORCO, ValidInstitutions.UCR],
)
@pytest.mark.parametrize(
    "role",
    [UserRoles.STUDENT, UserRoles.DEVELOPER, UserRoles.TEACHER],
)
def test_create_user(
    api_client,
    build_user_payload,
    role: UserRoles,
    institution: ValidInstitutions | None,
) -> None:
    request_payload = build_user_payload(role=role, institution=institution)

    created_user = create_user_via_api(api_client, request_payload)

    assert_user_matches_payload(
        created_user,
        request_payload=request_payload,
        role=role,
        institution=institution,
    )


def test_create_user_defaults_to_student_role(
    api_client,
    build_user_payload,
) -> None:
    request_payload = build_user_payload()

    created_user = create_user_via_api(api_client, request_payload)

    assert_user_matches_payload(
        created_user,
        request_payload=request_payload,
        role=UserRoles.STUDENT,
        institution=None,
    )
