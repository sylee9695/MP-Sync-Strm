from pathlib import Path
from string import Formatter
from typing import Any
from urllib.parse import quote

from sqlmodel import Session

from app.models.entities import StrmFile, StrmJob
from app.services.settings_service import get_setting_value

DEFAULT_STRM_URL_TEMPLATE = "{base_url}/{encoded_filename}?pickcode={encoded_pickcode}"
ALLOWED_TEMPLATE_FIELDS = {
    "url",
    "base_url",
    "filename",
    "encoded_filename",
    "pickcode",
    "encoded_pickcode",
    "path",
    "basename",
}


def _clean_base_url(value: str) -> str:
    return value.strip().rstrip("/")


def _safe_stem(filename: str, basename: str | None) -> str:
    candidate = Path(str(basename or Path(filename).stem).replace("\\", "/")).name
    return candidate or Path(filename).stem


def _relative_dir(target_path: str, root_path: str) -> Path:
    path = Path(target_path)
    parent = path.parent
    root = Path(root_path) if root_path else None
    if root and root_path and parent.is_absolute():
        try:
            parent = parent.relative_to(root)
        except ValueError:
            parent = Path(*[part for part in parent.parts if part not in {"/"}])
    elif parent.is_absolute():
        parent = Path(*[part for part in parent.parts if part not in {"/"}])
    clean_parts = [part for part in parent.parts if part not in {"", ".", "..", "/"}]
    return Path(*clean_parts) if clean_parts else Path()


def _validate_template(template: str) -> None:
    for _, field_name, _, _ in Formatter().parse(template):
        if field_name and field_name not in ALLOWED_TEMPLATE_FIELDS:
            raise ValueError(f"Unsupported strm.url_template placeholder: {field_name}")


def _build_playback_url(base_url: str, filename: str, pickcode: str, template: str, target_path: str | None, basename: str | None) -> str:
    _validate_template(template)
    encoded_filename = quote(filename)
    encoded_pickcode = quote(pickcode)
    default_url = f"{base_url}/{encoded_filename}?pickcode={encoded_pickcode}"
    values = {
        "url": default_url,
        "base_url": base_url,
        "filename": filename,
        "encoded_filename": encoded_filename,
        "pickcode": pickcode,
        "encoded_pickcode": encoded_pickcode,
        "path": target_path or "",
        "basename": basename or "",
    }
    return template.format(**values)


def create_strm_from_transfer(session: Session, media_item_id: int | None, parsed: dict[str, Any]) -> StrmJob | None:
    if parsed.get("ignored"):
        return None

    transfer = parsed.get("transfer") or {}
    target_path = transfer.get("target_path")
    filename = transfer.get("target_name")
    basename = transfer.get("target_basename")
    pickcode = transfer.get("pickcode")

    job = StrmJob(media_item_id=media_item_id, input_path=target_path, status="strm_failed")
    session.add(job)
    session.commit()
    session.refresh(job)

    try:
        if not target_path:
            raise ValueError("target_item.path is required")
        if not filename:
            raise ValueError("target_item.name is required")
        if not pickcode:
            raise ValueError("target_item.pickcode is required")

        base_url = _clean_base_url(get_setting_value(session, "strm.base_url", ""))
        if not base_url:
            raise ValueError("strm.base_url is required")

        output_root = Path(get_setting_value(session, "strm.output_dir", "/data/strm"))
        root_path = get_setting_value(session, "115.root_path", "")
        relative = _relative_dir(str(target_path), root_path)
        output_path = output_root / relative / f"{_safe_stem(str(filename), str(basename) if basename is not None else None)}.strm"
        resolved_root = output_root.resolve()
        resolved_output = output_path.resolve()
        if resolved_root not in resolved_output.parents and resolved_output != resolved_root:
            raise ValueError("Resolved STRM output path escapes strm.output_dir")

        template = get_setting_value(session, "strm.url_template", DEFAULT_STRM_URL_TEMPLATE) or DEFAULT_STRM_URL_TEMPLATE
        playback_url = _build_playback_url(base_url, str(filename), str(pickcode), template, str(target_path), str(basename) if basename is not None else None)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(playback_url, encoding="utf-8")

        job.status = "strm_ready"
        job.output_path = str(output_path)
        job.file_count = 1
        job.template_snapshot = template
        job.base_url_snapshot = base_url
        session.add(job)
        session.commit()
        session.refresh(job)

        session.add(StrmFile(strm_job_id=job.id, output_path=str(output_path), source_path=str(target_path), pickcode=str(pickcode), playback_url=playback_url))
        session.commit()
        session.refresh(job)
    except Exception as exc:
        job.status = "strm_failed"
        job.error_message = str(exc)
        session.add(job)
        session.commit()
        session.refresh(job)

    return job
