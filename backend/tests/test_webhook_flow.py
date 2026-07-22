from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.services.emby_service import EmbyClient
from app.services.telegram_service import TelegramNotifier


def login(client: TestClient) -> str:
    return client.post("/api/auth/login", json={"username": "admin", "password": "admin"}).json()["access_token"]


def save_settings(client: TestClient, token: str, settings: list[dict]):
    return client.put("/api/settings", headers={"Authorization": f"Bearer {token}"}, json={"settings": settings})


def payload(path: str = "/emby/Movies/Replay (2024)/Replay.2024.mkv", pickcode: str = "pick") -> dict:
    return {
        "type": "transfer.complete",
        "data": {
            "mediainfo": {"title": "Replay", "type": "电影"},
            "transferinfo": {"target_item": {"path": path, "name": "Replay.2024.mkv", "basename": "Replay.2024", "pickcode": pickcode}},
        },
    }


def test_webhook_rejects_missing_token():
    with TestClient(app) as client:
        response = client.post("/api/webhooks/moviepilot", json=payload())
    assert response.status_code == 401


def test_webhook_ignores_non_transfer_and_does_not_store():
    with TestClient(app) as client:
        token = login(client)
        save_settings(client, token, [{"key": "webhook.token", "value": "hook", "is_secret": True}])
        response = client.post("/api/webhooks/moviepilot?token=hook", json={"type": "download.complete"})
        events = client.get("/api/webhook-events", headers={"Authorization": f"Bearer {token}"}).json()
    assert response.status_code == 200
    assert response.json()["status"] == "ignored"
    assert events["total"] == 0


def test_transfer_complete_creates_records_and_strm(tmp_path: Path, monkeypatch):
    sent_messages: list[str] = []

    async def fake_refresh(self, server_url, api_key, library_id=None):
        return {"ok": True, "message": "refreshed", "details": {}}

    async def fake_send(self, bot_token, chat_id, message, proxy_url=None):
        sent_messages.append(message)
        return {"ok": True, "message": "sent", "details": {"message": message}}

    monkeypatch.setattr(EmbyClient, "refresh", fake_refresh)
    monkeypatch.setattr(TelegramNotifier, "send", fake_send)

    with TestClient(app) as client:
        token = login(client)
        save_settings(client, token, [
            {"key": "webhook.token", "value": "hook", "is_secret": True},
            {"key": "strm.base_url", "value": "http://play.example", "is_secret": False},
            {"key": "strm.output_dir", "value": str(tmp_path), "is_secret": False},
            {"key": "115.root_path", "value": "/emby", "is_secret": False},
            {"key": "emby.server_url", "value": "http://emby", "is_secret": False},
            {"key": "emby.api_key", "value": "key", "is_secret": True},
            {"key": "telegram.bot_token", "value": "bot", "is_secret": True},
            {"key": "telegram.chat_id", "value": "chat", "is_secret": False},
        ])
        response = client.post("/api/webhooks/moviepilot", headers={"X-Webhook-Token": "hook"}, json=payload())
        media = client.get("/api/media-items", headers={"Authorization": f"Bearer {token}"}).json()

    assert response.status_code == 200
    assert response.json()["process_status"] == "strm_ready"
    assert (tmp_path / "Movies/Replay (2024)/Replay.2024.strm").exists()
    assert media["total"] == 1
    assert media["items"][0]["title"] == "Replay"
    assert sent_messages[0].startswith("✅ STRM 生成成功\n")
    assert "🎬 媒体：Replay" in sent_messages[0]
    assert "📄 STRM 文件：\n" in sent_messages[0]
    assert "🔄 Emby：刷新成功" in sent_messages[0]
    assert "strm_ready" not in sent_messages[0]
