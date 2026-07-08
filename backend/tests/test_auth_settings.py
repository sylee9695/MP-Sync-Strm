from pathlib import Path

from fastapi.testclient import TestClient

from app.core.security import load_or_create_secret_key
from app.main import app


def test_load_or_create_secret_key_persists_value(tmp_path: Path):
    secret_path = tmp_path / "db" / "secret.key"

    first = load_or_create_secret_key(secret_path)
    second = load_or_create_secret_key(secret_path)

    assert first == second
    assert len(first) >= 32
    assert secret_path.read_text(encoding="utf-8") == first


def test_default_admin_can_login():
    with TestClient(app) as client:
        response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_settings_require_login():
    with TestClient(app) as client:
        response = client.get("/api/settings")
    assert response.status_code == 401


def test_logged_in_user_can_update_webhook_token():
    with TestClient(app) as client:
        token = client.post("/api/auth/login", json={"username": "admin", "password": "admin"}).json()["access_token"]
        response = client.put(
            "/api/settings",
            headers={"Authorization": f"Bearer {token}"},
            json={"settings": [{"key": "webhook.token", "value": "abc123", "is_secret": True}]},
        )
    assert response.status_code == 200
    item = next(row for row in response.json()["settings"] if row["key"] == "webhook.token")
    assert item["value"] == "abc123"
