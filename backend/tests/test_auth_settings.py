from pathlib import Path

from app.core.security import load_or_create_secret_key


def test_load_or_create_secret_key_persists_value(tmp_path: Path):
    secret_path = tmp_path / "db" / "secret.key"

    first = load_or_create_secret_key(secret_path)
    second = load_or_create_secret_key(secret_path)

    assert first == second
    assert len(first) >= 32
    assert secret_path.read_text(encoding="utf-8") == first
