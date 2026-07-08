from pathlib import Path

from sqlmodel import Session

from app.models.entities import Setting
from app.services.moviepilot_parser import parse_moviepilot_payload
from app.services.strm_service import create_strm_from_transfer


TRANSFER_PAYLOAD = {
    "type": "transfer.complete",
    "data": {
        "mediainfo": {"title": "Novembre", "type": "电影"},
        "transferinfo": {
            "target_item": {
                "path": "/emby/影视/电影/Novembre (2022)/Novembre.2022.mkv",
                "name": "Novembre.2022.mkv",
                "basename": "Novembre.2022",
                "pickcode": "ecjq9ichcb40lzlvx",
            }
        },
    },
}


def put_setting(session: Session, key: str, value: str, is_secret: bool = False) -> None:
    item = session.get(Setting, key)
    if item is None:
        session.add(Setting(key=key, value=value, is_secret=is_secret))
    else:
        item.value = value
    session.commit()


def test_parse_transfer_complete_extracts_target_item():
    parsed = parse_moviepilot_payload(TRANSFER_PAYLOAD)
    assert parsed["event_type"] == "transfer.complete"
    assert parsed["media_title"] == "Novembre"
    assert parsed["input_path"] == "/emby/影视/电影/Novembre (2022)/Novembre.2022.mkv"
    assert parsed["transfer"]["pickcode"] == "ecjq9ichcb40lzlvx"


def test_parse_non_transfer_complete_is_ignored():
    parsed = parse_moviepilot_payload({"type": "download.complete"})
    assert parsed["event_type"] == "download.complete"
    assert parsed["ignored"] is True


def test_strm_requires_base_url(session: Session, tmp_path: Path):
    put_setting(session, "strm.output_dir", str(tmp_path))
    put_setting(session, "115.root_path", "/emby")
    job = create_strm_from_transfer(session, None, parse_moviepilot_payload(TRANSFER_PAYLOAD))
    assert job is not None
    assert job.status == "strm_failed"
    assert "strm.base_url" in (job.error_message or "")


def test_strm_writes_mapped_file(session: Session, tmp_path: Path):
    put_setting(session, "strm.base_url", "http://play.example")
    put_setting(session, "strm.output_dir", str(tmp_path))
    put_setting(session, "115.root_path", "/emby")
    put_setting(session, "strm.url_template", "{base_url}/{encoded_filename}?pickcode={encoded_pickcode}")

    job = create_strm_from_transfer(session, None, parse_moviepilot_payload(TRANSFER_PAYLOAD))

    expected = tmp_path / "影视/电影/Novembre (2022)/Novembre.2022.strm"
    assert job is not None
    assert job.status == "strm_ready"
    assert expected.read_text(encoding="utf-8") == "http://play.example/Novembre.2022.mkv?pickcode=ecjq9ichcb40lzlvx"


def test_strm_rejects_unknown_template_placeholder(session: Session, tmp_path: Path):
    put_setting(session, "strm.base_url", "http://play.example")
    put_setting(session, "strm.output_dir", str(tmp_path))
    put_setting(session, "strm.url_template", "{missing}")
    job = create_strm_from_transfer(session, None, parse_moviepilot_payload(TRANSFER_PAYLOAD))
    assert job is not None
    assert job.status == "strm_failed"
    assert "missing" in (job.error_message or "")


def test_strm_sanitizes_basename_path_segments(session: Session, tmp_path: Path):
    payload = TRANSFER_PAYLOAD.copy()
    payload["data"] = {**TRANSFER_PAYLOAD["data"]}
    payload["data"]["transferinfo"] = {"target_item": dict(TRANSFER_PAYLOAD["data"]["transferinfo"]["target_item"])}
    payload["data"]["transferinfo"]["target_item"]["basename"] = "../outside/Novembre.2022"
    put_setting(session, "strm.base_url", "http://play.example")
    put_setting(session, "strm.output_dir", str(tmp_path))
    put_setting(session, "115.root_path", "/emby")

    job = create_strm_from_transfer(session, None, parse_moviepilot_payload(payload))

    assert job is not None
    assert job.status == "strm_ready"
    assert (tmp_path / "影视/电影/Novembre (2022)/Novembre.2022.strm").exists()
    assert not (tmp_path / "影视/电影/outside/Novembre.2022.strm").exists()
