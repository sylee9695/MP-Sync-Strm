import httpx


class EmbyClient:
    async def test(self, server_url: str, api_key: str) -> dict:
        if not server_url or not api_key:
            return {"ok": False, "message": "Emby server URL and API key are required", "details": {}}
        url = f"{server_url.rstrip('/')}/System/Info?api_key={api_key}"
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(url)
            return {
                "ok": response.is_success,
                "message": "Emby 连接成功" if response.is_success else f"Emby 连接失败: HTTP {response.status_code}",
                "details": {"status_code": response.status_code},
            }
        except Exception as exc:
            return {"ok": False, "message": f"Emby 连接失败: {exc}", "details": {}}

    async def refresh(self, server_url: str, api_key: str, library_id: str | None = None) -> dict:
        if not server_url or not api_key:
            return {"ok": False, "message": "Emby server URL and API key are required", "details": {}}
        path = f"/Items/{library_id}/Refresh" if library_id else "/Library/Refresh"
        url = f"{server_url.rstrip('/')}{path}?api_key={api_key}"
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.post(url)
            return {
                "ok": response.is_success,
                "message": "Emby 刷新已触发" if response.is_success else f"Emby 刷新失败: HTTP {response.status_code}",
                "details": {"status_code": response.status_code},
            }
        except Exception as exc:
            return {"ok": False, "message": f"Emby 刷新失败: {exc}", "details": {"url": url}}
