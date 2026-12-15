from __future__ import annotations

import pytest

from app_test.e2e.api.accounts.users.user_requests import create_user_via_api
from backend.accounts import (
    CreateUserFullPayload,
    UserRead,
    UserRoles,
    ValidInstitutions,
)


def assert_user_matches_payload(
    created_user: UserRead,
    request_payload: CreateUserFullPayload,
    role: UserRoles,
    institution: ValidInstitutions | None,
) -> None:
    """Check the client-visible fields of a created user."""
    user = request_payload.user

    assert created_user.id is not None
    assert created_user.first_name == user.first_name
    assert created_user.last_name == user.last_name
    assert created_user.username == user.username
    assert created_user.email == user.email
    assert created_user.roles == [role.value]
    assert created_user.institution == institution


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
