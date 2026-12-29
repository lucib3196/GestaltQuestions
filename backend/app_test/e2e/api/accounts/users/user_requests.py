from fastapi.testclient import TestClient

from backend.accounts import CreateUserFullPayload, UserRead


def create_user_via_api(
    api_client: TestClient, request_payload: CreateUserFullPayload
) -> UserRead:
    """Create a user through the API and return its response payload."""
    response = api_client.post("/users/", json=request_payload.model_dump())
    assert response.status_code == 200
    return UserRead.model_validate(response.json())
