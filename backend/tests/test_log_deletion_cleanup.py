from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.main import app
from app.models.entities import MediaItem, Setting, StrmFile, StrmJob, WebhookEvent


def login(client: TestClient) -> str:
    return client.post("/api/auth/login", json={"username": "admin", "password": "admin"}).json()["access_token"]


def create_flow(client: TestClient, token: str, tmp_path: Path):
    client.put("/api/settings", headers={"Authorization": f"Bearer {token}"}, json={"settings": [
        {"key": "webhook.token", "value": "hook", "is_secret": True},
        {"key": "strm.base_url", "value": "http://play.example", "is_secret": False},
        {"key": "strm.output_dir", "value": str(tmp_path), "is_secret": False},
        {"key": "115.root_path", "value": "/emby", "is_secret": False},
    ]})
    payload = {
        "type": "transfer.complete",
        "data": {
            "mediainfo": {"title": "Replay"},
            "transferinfo": {
                "target_item": {
                    "path": "/emby/Movies/Replay/Replay.mkv",
                    "name": "Replay.mkv",
                    "basename": "Replay",
                    "pickcode": "pc",
                }
            },
        },
    }
    return client.post("/api/webhooks/moviepilot?token=hook", json=payload)


def test_delete_webhook_log_does_not_delete_media_or_strm(tmp_path: Path):
    with TestClient(app) as client:
        token = login(client)
        response = create_flow(client, token, tmp_path)
        event_id = response.json()["id"]
        strm_path = tmp_path / "Movies/Replay/Replay.strm"
        delete = client.delete(f"/api/webhook-events/{event_id}", headers={"Authorization": f"Bearer {token}"})
        media = client.get("/api/media-items", headers={"Authorization": f"Bearer {token}"}).json()

    assert delete.status_code == 200
    assert delete.json()["deleted"] == 1
    assert media["total"] == 1
    assert strm_path.exists()


def test_delete_media_log_does_not_delete_webhook_or_strm(tmp_path: Path):
    with TestClient(app) as client:
        token = login(client)
        create_flow(client, token, tmp_path)
        media_id = client.get("/api/media-items", headers={"Authorization": f"Bearer {token}"}).json()["items"][0]["id"]
        strm_path = tmp_path / "Movies/Replay/Replay.strm"
        delete = client.delete(f"/api/media-items/{media_id}", headers={"Authorization": f"Bearer {token}"})
        events = client.get("/api/webhook-events", headers={"Authorization": f"Bearer {token}"}).json()

    assert delete.status_code == 200
    assert delete.json()["deleted"] == 1
    assert events["total"] == 1
    assert strm_path.exists()


def test_deleting_logs_does_not_block_future_strm_generation(tmp_path: Path):
    with TestClient(app) as client:
        token = login(client)
        first = create_flow(client, token, tmp_path)
        event_id = first.json()["id"]
        media_id = client.get("/api/media-items", headers={"Authorization": f"Bearer {token}"}).json()["items"][0]["id"]
        client.delete(f"/api/webhook-events/{event_id}", headers={"Authorization": f"Bearer {token}"})
        client.delete(f"/api/media-items/{media_id}", headers={"Authorization": f"Bearer {token}"})
        second = create_flow(client, token, tmp_path)

    assert second.status_code == 200
    assert second.json()["process_status"] == "strm_ready"


def test_clear_buttons_have_independent_scopes(tmp_path: Path):
    with TestClient(app) as client:
        token = login(client)
        create_flow(client, token, tmp_path)
        clear_webhooks = client.post("/api/webhook-events/clear", headers={"Authorization": f"Bearer {token}"})
        media_after_webhook_clear = client.get("/api/media-items", headers={"Authorization": f"Bearer {token}"}).json()
        create_flow(client, token, tmp_path)
        clear_media = client.post("/api/media-items/clear", headers={"Authorization": f"Bearer {token}"})
        webhooks_after_media_clear = client.get("/api/webhook-events", headers={"Authorization": f"Bearer {token}"}).json()

    assert clear_webhooks.json()["deleted"] == 1
    assert media_after_webhook_clear["total"] == 1
    assert clear_media.json()["deleted"] == 2
    assert webhooks_after_media_clear["total"] == 1
    assert (tmp_path / "Movies/Replay/Replay.strm").exists()


def test_retention_cleanup_removes_old_database_logs_without_deleting_strm(session: Session, tmp_path: Path):
    from app.services.log_cleanup_service import cleanup_expired_logs

    old_time = datetime.now(timezone.utc) - timedelta(days=10)
    strm_path = tmp_path / "kept.strm"
    strm_path.write_text("playback", encoding="utf-8")

    setting = session.get(Setting, "logs.retention_days")
    assert setting is not None
    setting.value = "1"
    session.add(setting)
    event = WebhookEvent(received_at=old_time, event_type="transfer.complete", raw_body="{}")
    media = MediaItem(created_at=old_time, title="Old", input_path="/emby/Old.mkv", filename="Old.mkv", status="strm_ready")
    session.add(event)
    session.add(media)
    session.commit()
    session.refresh(media)
    job = StrmJob(created_at=old_time, media_item_id=media.id, output_path=str(strm_path), status="strm_ready")
    session.add(job)
    session.commit()
    session.refresh(job)
    session.add(StrmFile(created_at=old_time, strm_job_id=job.id, output_path=str(strm_path), playback_url="playback"))
    session.commit()

    result = cleanup_expired_logs(session)

    assert result["deleted_webhook_events"] == 1
    assert result["deleted_media_items"] == 1
    assert session.exec(select(WebhookEvent)).all() == []
    assert session.exec(select(MediaItem)).all() == []
    assert strm_path.exists()
