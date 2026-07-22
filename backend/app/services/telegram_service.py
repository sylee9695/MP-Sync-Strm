import httpx

from app.services.notification_service import format_telegram_test_notification


class TelegramNotifier:
    async def test(self, bot_token: str, chat_id: str, proxy_url: str | None = None) -> dict:
        return await self.send(bot_token, chat_id, format_telegram_test_notification(), proxy_url)

    async def send(self, bot_token: str, chat_id: str, message: str, proxy_url: str | None = None) -> dict:
        if not bot_token or not chat_id:
            return {"ok": False, "message": "Telegram bot token and chat id are required", "details": {}}
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        try:
            async with httpx.AsyncClient(timeout=20, proxy=proxy_url or None) as client:
                response = await client.post(url, json={"chat_id": chat_id, "text": message})
            return {
                "ok": response.is_success,
                "message": "Telegram 发送成功" if response.is_success else f"Telegram 发送失败: HTTP {response.status_code}",
                "details": {"status_code": response.status_code},
            }
        except Exception as exc:
            return {"ok": False, "message": f"Telegram 发送失败: {exc}", "details": {}}
