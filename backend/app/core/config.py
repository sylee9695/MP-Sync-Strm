from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "MP Sync Strm"
    api_prefix: str = "/api"
    data_dir: Path = Path("/data")
    db_path: Path = Path("/data/db/app.db")
    secret_key_path: Path = Path("/data/db/secret.key")
    access_token_expire_minutes: int = 60 * 24 * 7
    webhook_max_body_bytes: int = 1024 * 1024
    static_dir: Path = Path("/app/static")

    model_config = SettingsConfigDict(env_prefix="MP_SYNC_", env_file=".env", extra="ignore")


settings = Settings()
