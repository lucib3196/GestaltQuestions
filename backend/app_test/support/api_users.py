from fastapi.testclient import TestClient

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


def create_user_via_api(
    api_client: TestClient, request_payload: CreateUserFullPayload
) -> UserRead:
    """Create a user through the API and return its response payload."""
    response = api_client.post("/users/", json=request_payload.model_dump())
    assert response.status_code == 200
    return UserRead.model_validate(response.json())
