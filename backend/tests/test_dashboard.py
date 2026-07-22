from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.main import app
from app.models.entities import WebhookEvent


def test_dashboard_counts_naive_sqlite_datetimes(test_engine) -> None:
    now = datetime.now(timezone.utc)
    with Session(test_engine) as session:
        session.add(WebhookEvent(received_at=now.replace(tzinfo=None), event_type="transfer.complete"))
        session.add(WebhookEvent(received_at=(now - timedelta(days=1)).replace(tzinfo=None), event_type="transfer.complete"))
        session.commit()

    with TestClient(app, raise_server_exceptions=False) as client:
        token = client.post("/api/auth/login", json={"username": "admin", "password": "admin"}).json()["access_token"]
        response = client.get("/api/dashboard", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["webhook_today"] == 1
    assert response.json()["webhook_total"] == 2
