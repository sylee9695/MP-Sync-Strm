from typing import Any


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def parse_moviepilot_payload(raw: dict[str, Any]) -> dict[str, Any]:
    event_type = raw.get("type") or raw.get("event") or raw.get("event_type")
    data = _as_dict(raw.get("data"))
    transferinfo = _as_dict(data.get("transferinfo"))
    target_item = _as_dict(transferinfo.get("target_item"))
    mediainfo = _as_dict(data.get("mediainfo"))
    meta = _as_dict(data.get("meta"))

    if event_type != "transfer.complete":
        return {"event_type": event_type, "ignored": True, "raw": raw}

    target_path = target_item.get("path")
    target_name = target_item.get("name")
    target_basename = target_item.get("basename")
    title = mediainfo.get("title") or meta.get("title") or target_basename or target_name

    return {
        "event_type": event_type,
        "ignored": False,
        "media_title": title,
        "media_type": mediainfo.get("type") or meta.get("type") or target_item.get("type"),
        "input_path": target_path,
        "transfer": {
            "target_path": target_path,
            "target_name": target_name,
            "target_basename": target_basename,
            "target_extension": target_item.get("extension"),
            "pickcode": target_item.get("pickcode"),
        },
        "raw": raw,
    }
