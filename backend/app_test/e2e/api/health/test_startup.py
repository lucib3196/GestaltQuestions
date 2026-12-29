from unittest.mock import patch


def test_startup_connection(api_client) -> None:
    response = api_client.get("/health/live")
    response.json()
    assert response.status_code == 200
    assert response.json() == {
        "message": "The API is LIVE!!",
        "status": "ok",
        "service": "backend",
    }


def test_database_health(api_client) -> None:
    response = api_client.get("/health/db")
    assert response.status_code == 200
    data = response.json()
    assert data
    assert data.get("status") == "ok"
    assert data.get("database") == "connected"


def test_firebase_health(
    api_client,
    raw_storage,
) -> None:
    if raw_storage.get_storage_type() == "local":
        with patch("firebase_admin.get_app", side_effect=ValueError):
            response = api_client.get("/health/firebase")
        assert response.status_code == 503
        assert response.json()["detail"] == "Firebase Admin app is not initialized"
        return

    response = api_client.get("/health/firebase")
    assert response.status_code == 200

    data = response.json()
    assert data
    assert data.get("status") == "ok"
    assert data.get("firebase") == "initialized"
