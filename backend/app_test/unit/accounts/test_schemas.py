import pytest
from pydantic import ValidationError

from backend.accounts import UserCreate

INVALID_USERS = [
    {
        "last_name": "Smith",
        "username": "alice",
        "email": "alice_test.com",
    },
    {
        "first_name": "Alice",
        "last_name": "Smith",
        "username": "alice",
        "email": "not-an-email",
    },
]


@pytest.mark.parametrize("user_data", INVALID_USERS)
def test_user_create_invalid_data_raises(user_data: dict[str, str]) -> None:
    """Reject invalid user payloads before persistence."""
    defaults = {
        "first_name": "Luciano",
        "last_name": "Bermudez",
        "username": "luci123",
        "email": "luci123@email.com",
        "password": "1234",
    }
    with pytest.raises(ValidationError):
        UserCreate(**(defaults | user_data))
