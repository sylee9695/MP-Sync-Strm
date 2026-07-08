# MP Sync Strm Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the approved MP Sync Strm full-stack system in `/data/mpsyncstrm`, including FastAPI backend, Vue 3 admin UI, SQLite persistence, STRM generation, Docker single-container deployment, and verification.

**Architecture:** The backend is a small layered FastAPI service with SQLModel persistence and focused services for settings, auth, MoviePilot parsing, STRM generation, Emby, Telegram, and log cleanup. The frontend is a Vue 3/Vite admin console with left navigation, protected routes, and pages for dashboard, webhook logs, media records, settings, and system status. Docker uses a multi-stage build: frontend assets are built first, then copied into the Python 3.13 FastAPI image served on one port.

**Tech Stack:** Python 3.13, uv, FastAPI, SQLModel, SQLite, Pydantic Settings, python-jose, passlib[bcrypt], httpx, pytest, Vue 3, Vite, Vue Router, lucide-vue-next, Docker Compose.

---

## Source Spec

Implement according to `docs/superpowers/specs/2026-07-08-mp-sync-strm-design.md`.

## Planned File Structure

Create these backend files:

```text
backend/pyproject.toml
backend/uv.toml
backend/app/__init__.py
backend/app/main.py
backend/app/api/__init__.py
backend/app/api/deps.py
backend/app/api/routes.py
backend/app/core/__init__.py
backend/app/core/config.py
backend/app/core/security.py
backend/app/db/__init__.py
backend/app/db/session.py
backend/app/models/__init__.py
backend/app/models/entities.py
backend/app/schemas/__init__.py
backend/app/schemas/api.py
backend/app/services/__init__.py
backend/app/services/bootstrap.py
backend/app/services/settings_service.py
backend/app/services/moviepilot_parser.py
backend/app/services/strm_service.py
backend/app/services/emby_service.py
backend/app/services/telegram_service.py
backend/app/services/log_cleanup_service.py
backend/tests/conftest.py
backend/tests/test_auth_settings.py
backend/tests/test_moviepilot_strm.py
backend/tests/test_webhook_flow.py
backend/tests/test_log_deletion_cleanup.py
```

Create these frontend files:

```text
frontend/package.json
frontend/package-lock.json
frontend/index.html
frontend/vite.config.js
frontend/src/main.js
frontend/src/App.vue
frontend/src/router/index.js
frontend/src/api/client.js
frontend/src/styles.css
frontend/src/views/Login.vue
frontend/src/views/Dashboard.vue
frontend/src/views/MediaRecords.vue
frontend/src/views/WebhookLogs.vue
frontend/src/views/Settings.vue
frontend/src/views/SystemStatus.vue
```

Create deployment and docs files:

```text
Dockerfile
docker-compose.yml
README.md
```

## Shared Conventions

Use these constants and status strings consistently:

```python
DEFAULT_DB_PATH = "/data/db/app.db"
DEFAULT_SECRET_PATH = "/data/db/secret.key"
DEFAULT_STRM_OUTPUT_DIR = "/data/strm"
DEFAULT_STRM_TEMPLATE = "{base_url}/{encoded_filename}?pickcode={encoded_pickcode}"
DEFAULT_LOG_RETENTION_DAYS = "90"

STATUS_PARSED = "parsed"
STATUS_IGNORED = "ignored"
STATUS_STRM_READY = "strm_ready"
STATUS_STRM_FAILED = "strm_failed"
STATUS_SKIPPED = "skipped"
STATUS_COMPLETED = "completed"
STATUS_FAILED = "failed"
```

Use these local commands:

```bash
cd /data/mpsyncstrm/backend
uv sync
uv run pytest
uv run uvicorn app.main:app --reload

cd /data/mpsyncstrm/frontend
npm install
npm run build

cd /data/mpsyncstrm
docker compose build
```

---

### Task 1: Backend Project Skeleton, Configuration, Database, and Bootstrap

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/uv.toml`
- Create: `backend/app/main.py`
- Create: `backend/app/core/config.py`
- Create: `backend/app/core/security.py`
- Create: `backend/app/db/session.py`
- Create: `backend/app/models/entities.py`
- Create: `backend/app/services/bootstrap.py`
- Create: `backend/tests/conftest.py`
- Create: package `__init__.py` files under `backend/app/**`

- [ ] **Step 1: Create backend dependency manifest**

Write `backend/pyproject.toml` with Python 3.13 and uv-managed dependencies:

```toml
[project]
name = "mp-sync-strm"
version = "0.1.0"
description = "MoviePilot webhook collector and STRM automation service"
requires-python = ">=3.13"
dependencies = [
  "fastapi>=0.116.0",
  "uvicorn[standard]>=0.35.0",
  "sqlmodel>=0.0.24",
  "pydantic-settings>=2.10.0",
  "python-jose[cryptography]>=3.5.0",
  "passlib[bcrypt]>=1.7.4",
  "httpx>=0.28.0",
  "python-multipart>=0.0.20"
]

[dependency-groups]
dev = [
  "pytest>=8.4.0",
  "pytest-asyncio>=1.0.0",
  "pytest-cov>=6.2.0"
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
pythonpath = ["."]
```

Create `backend/uv.toml`:

```toml
python-preference = "managed"
```

Run:

```bash
cd /data/mpsyncstrm/backend
uv sync
```

Expected: uv creates `.venv` and `uv.lock` without errors.

- [ ] **Step 2: Write configuration and secret-key tests first**

Create `backend/tests/test_auth_settings.py` with these initial tests:

```python
from pathlib import Path

from app.core.security import load_or_create_secret_key


def test_load_or_create_secret_key_persists_value(tmp_path: Path):
    secret_path = tmp_path / "db" / "secret.key"

    first = load_or_create_secret_key(secret_path)
    second = load_or_create_secret_key(secret_path)

    assert first == second
    assert len(first) >= 32
    assert secret_path.read_text(encoding="utf-8") == first
```

Run:

```bash
cd /data/mpsyncstrm/backend
uv run pytest tests/test_auth_settings.py::test_load_or_create_secret_key_persists_value -v
```

Expected: FAIL because `app.core.security` does not exist yet.

- [ ] **Step 3: Implement config and secret key creation**

Create `backend/app/core/config.py`:

```python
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
```

Create `backend/app/core/security.py` with secret persistence and password/JWT helpers:

```python
from datetime import datetime, timedelta, timezone
from pathlib import Path
import secrets

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

ALGORITHM = "HS256"
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def load_or_create_secret_key(path: Path | None = None) -> str:
    secret_path = path or settings.secret_key_path
    secret_path.parent.mkdir(parents=True, exist_ok=True)
    if secret_path.exists():
        value = secret_path.read_text(encoding="utf-8").strip()
        if value:
            return value
    value = secrets.token_urlsafe(48)
    secret_path.write_text(value, encoding="utf-8")
    secret_path.chmod(0o600)
    return value


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def create_access_token(subject: str, secret_key: str | None = None) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": subject, "exp": expires}
    return jwt.encode(payload, secret_key or load_or_create_secret_key(), algorithm=ALGORITHM)


def decode_access_token(token: str, secret_key: str | None = None) -> str | None:
    try:
        payload = jwt.decode(token, secret_key or load_or_create_secret_key(), algorithms=[ALGORITHM])
    except JWTError:
        return None
    subject = payload.get("sub")
    return str(subject) if subject else None
```

Run the test again. Expected: PASS.

- [ ] **Step 4: Add SQLModel entities**

Create `backend/app/models/entities.py` with focused table models. Include nullable links for deletion decoupling:

```python
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    __tablename__ = "users"
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    password_hash: str
    created_at: datetime = Field(default_factory=now_utc)
    updated_at: datetime = Field(default_factory=now_utc)


class Setting(SQLModel, table=True):
    __tablename__ = "settings"
    key: str = Field(primary_key=True)
    value: str = ""
    is_secret: bool = False
    updated_at: datetime = Field(default_factory=now_utc)


class WebhookEvent(SQLModel, table=True):
    __tablename__ = "webhook_events"
    id: Optional[int] = Field(default=None, primary_key=True)
    received_at: datetime = Field(default_factory=now_utc, index=True)
    source_ip: str | None = None
    event_type: str | None = Field(default=None, index=True)
    headers_json: str = "{}"
    raw_body: str = ""
    parse_status: str = Field(default="parsed", index=True)
    process_status: str | None = Field(default=None, index=True)
    media_title: str | None = Field(default=None, index=True)
    input_path: str | None = None
    parsed_payload_json: str = "{}"
    error_message: str | None = None


class MediaItem(SQLModel, table=True):
    __tablename__ = "media_items"
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=now_utc, index=True)
    webhook_event_id: int | None = Field(default=None, index=True)
    title: str | None = Field(default=None, index=True)
    media_type: str | None = None
    input_path: str
    filename: str
    basename: str | None = None
    pickcode: str | None = None
    status: str = Field(default="strm_failed", index=True)


class StrmJob(SQLModel, table=True):
    __tablename__ = "strm_jobs"
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=now_utc, index=True)
    media_item_id: int | None = Field(default=None, index=True)
    input_path: str | None = None
    output_path: str | None = None
    status: str = Field(default="strm_failed", index=True)
    error_message: str | None = None
    file_count: int = 0
    template_snapshot: str | None = None
    base_url_snapshot: str | None = None


class StrmFile(SQLModel, table=True):
    __tablename__ = "strm_files"
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=now_utc, index=True)
    strm_job_id: int | None = Field(default=None, index=True)
    output_path: str
    source_path: str | None = None
    pickcode: str | None = None
    playback_url: str | None = None


class EmbyJob(SQLModel, table=True):
    __tablename__ = "emby_jobs"
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=now_utc, index=True)
    trigger: str | None = None
    status: str
    error_message: str | None = None


class NotificationLog(SQLModel, table=True):
    __tablename__ = "notification_logs"
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=now_utc, index=True)
    channel: str = "telegram"
    status: str
    message: str | None = None
    error_message: str | None = None
```

Export these in `backend/app/models/__init__.py`.

- [ ] **Step 5: Add database session and bootstrap**

Create `backend/app/db/session.py`:

```python
from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from app.core.config import settings


def database_url() -> str:
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{settings.db_path}"


engine = create_engine(database_url(), connect_args={"check_same_thread": False})


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
```

Create `backend/app/services/bootstrap.py`:

```python
import secrets

from sqlmodel import Session, select

from app.core.security import hash_password, load_or_create_secret_key
from app.models.entities import Setting, User

DEFAULT_SETTINGS: dict[str, tuple[str, bool]] = {
    "webhook.token": ("", True),
    "strm.base_url": ("", False),
    "strm.output_dir": ("/data/strm", False),
    "strm.url_template": ("{base_url}/{encoded_filename}?pickcode={encoded_pickcode}", False),
    "115.root_path": ("", False),
    "emby.server_url": ("", False),
    "emby.api_key": ("", True),
    "emby.library_id": ("", False),
    "telegram.bot_token": ("", True),
    "telegram.chat_id": ("", False),
    "telegram.proxy_url": ("", False),
    "logs.retention_days": ("90", False),
}


def bootstrap_defaults(session: Session) -> None:
    load_or_create_secret_key()
    user = session.exec(select(User)).first()
    if user is None:
        session.add(User(username="admin", password_hash=hash_password("admin")))

    for key, (default_value, is_secret) in DEFAULT_SETTINGS.items():
        existing = session.get(Setting, key)
        value = secrets.token_urlsafe(24) if key == "webhook.token" and not default_value else default_value
        if existing is None:
            session.add(Setting(key=key, value=value, is_secret=is_secret))
    session.commit()
```

- [ ] **Step 6: Add FastAPI app boot lifecycle**

Create `backend/app/main.py`:

```python
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlmodel import Session

from app.core.config import settings
from app.db.session import engine, init_db
from app.services.bootstrap import bootstrap_defaults


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with Session(engine) as session:
        bootstrap_defaults(session)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


static_dir = settings.static_dir
if static_dir.exists():
    app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        index = static_dir / "index.html"
        return FileResponse(index)
```

Run:

```bash
cd /data/mpsyncstrm/backend
uv run pytest tests/test_auth_settings.py -v
uv run python -c "from app.db.session import init_db; init_db(); print('ok')"
```

Expected: tests pass and command prints `ok`.

- [ ] **Step 7: Commit backend skeleton**

```bash
git add backend
git commit -m "feat: scaffold backend app"
```

---

### Task 2: Auth, Settings, Schemas, and Protected API Basics

**Files:**
- Create: `backend/app/api/deps.py`
- Create: `backend/app/api/routes.py`
- Create: `backend/app/schemas/api.py`
- Create: `backend/app/services/settings_service.py`
- Modify: `backend/app/main.py`
- Modify: `backend/tests/test_auth_settings.py`

- [ ] **Step 1: Extend auth/settings tests first**

Append tests to `backend/tests/test_auth_settings.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


def test_default_admin_can_login():
    with TestClient(app) as client:
        response = client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_settings_require_login():
    with TestClient(app) as client:
        response = client.get("/api/settings")
    assert response.status_code == 401


def test_logged_in_user_can_update_webhook_token():
    with TestClient(app) as client:
        token = client.post("/api/auth/login", json={"username": "admin", "password": "admin"}).json()["access_token"]
        response = client.put(
            "/api/settings",
            headers={"Authorization": f"Bearer {token}"},
            json={"settings": [{"key": "webhook.token", "value": "abc123", "is_secret": True}]},
        )
    assert response.status_code == 200
    item = next(row for row in response.json()["settings"] if row["key"] == "webhook.token")
    assert item["value"] == "abc123"
```

Run:

```bash
cd /data/mpsyncstrm/backend
uv run pytest tests/test_auth_settings.py -v
```

Expected: FAIL because routes and schemas are not implemented.

- [ ] **Step 2: Add API schemas**

Create `backend/app/schemas/api.py` with request and response models:

```python
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    username: str


class ProfileUpdateRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)


class PasswordUpdateRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=1)


class SettingItem(BaseModel):
    key: str
    value: str
    is_secret: bool = False


class SettingsPayload(BaseModel):
    settings: list[SettingItem]


class TestResponse(BaseModel):
    ok: bool
    message: str
    details: dict = Field(default_factory=dict)
```

- [ ] **Step 3: Implement settings service**

Create `backend/app/services/settings_service.py`:

```python
from datetime import datetime, timezone

from sqlmodel import Session, select

from app.models.entities import Setting

VISIBLE_SECRET_KEYS = {"webhook.token"}


def get_setting_value(session: Session, key: str, default: str = "") -> str:
    item = session.get(Setting, key)
    return item.value if item is not None else default


def list_settings(session: Session) -> list[Setting]:
    return list(session.exec(select(Setting).order_by(Setting.key)).all())


def upsert_settings(session: Session, values: list[dict[str, object]]) -> list[Setting]:
    for entry in values:
        key = str(entry["key"])
        value = str(entry.get("value", ""))
        is_secret = bool(entry.get("is_secret", False))
        item = session.get(Setting, key)
        if item is None:
            item = Setting(key=key, value=value, is_secret=is_secret)
            session.add(item)
        else:
            item.value = value
            item.is_secret = is_secret
            item.updated_at = datetime.now(timezone.utc)
    session.commit()
    return list_settings(session)


def serialize_setting(item: Setting) -> dict[str, object]:
    value = item.value
    if item.is_secret and item.key not in VISIBLE_SECRET_KEYS and value:
        value = "********"
    return {"key": item.key, "value": value, "is_secret": item.is_secret}
```

- [ ] **Step 4: Implement auth dependencies and routes**

Create `backend/app/api/deps.py`:

```python
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session, select

from app.core.security import decode_access_token
from app.db.session import get_session
from app.models.entities import User

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    session: Annotated[Session, Depends(get_session)],
) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    username = decode_access_token(credentials.credentials)
    if not username:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = session.exec(select(User).where(User.username == username)).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return user
```

Create `backend/app/api/routes.py` with auth and settings endpoints:

```python
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.api.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_session
from app.models.entities import User
from app.schemas.api import (
    LoginRequest,
    PasswordUpdateRequest,
    ProfileUpdateRequest,
    SettingsPayload,
    TokenResponse,
    UserResponse,
)
from app.services.settings_service import list_settings, serialize_setting, upsert_settings

router = APIRouter()


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, session: Annotated[Session, Depends(get_session)]) -> TokenResponse:
    user = session.exec(select(User).where(User.username == payload.username)).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    return TokenResponse(access_token=create_access_token(user.username))


@router.post("/auth/logout")
def logout() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/auth/me", response_model=UserResponse)
def me(user: Annotated[User, Depends(get_current_user)]) -> UserResponse:
    return UserResponse(id=user.id or 0, username=user.username)


@router.put("/auth/profile", response_model=UserResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> UserResponse:
    existing = session.exec(select(User).where(User.username == payload.username, User.id != user.id)).first()
    if existing is not None:
        raise HTTPException(status_code=409, detail="Username already exists")
    user.username = payload.username
    user.updated_at = datetime.now(timezone.utc)
    session.add(user)
    session.commit()
    session.refresh(user)
    return UserResponse(id=user.id or 0, username=user.username)


@router.put("/auth/password", response_model=UserResponse)
def update_password(
    payload: PasswordUpdateRequest,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> UserResponse:
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.password_hash = hash_password(payload.new_password)
    user.updated_at = datetime.now(timezone.utc)
    session.add(user)
    session.commit()
    return UserResponse(id=user.id or 0, username=user.username)


@router.get("/settings", response_model=SettingsPayload)
def get_settings(_: Annotated[User, Depends(get_current_user)], session: Annotated[Session, Depends(get_session)]) -> SettingsPayload:
    return SettingsPayload(settings=[serialize_setting(item) for item in list_settings(session)])


@router.put("/settings", response_model=SettingsPayload)
def put_settings(
    payload: SettingsPayload,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> SettingsPayload:
    items = upsert_settings(session, [item.model_dump() for item in payload.settings])
    return SettingsPayload(settings=[serialize_setting(item) for item in items])
```

Modify `backend/app/main.py` to include the router. Add this import near the other imports:

```python
from app.api.routes import router
```

Add this line after `app = FastAPI(...)` and before static file mounting:

```python
app.include_router(router, prefix=settings.api_prefix)
```

- [ ] **Step 5: Run auth/settings tests**

```bash
cd /data/mpsyncstrm/backend
uv run pytest tests/test_auth_settings.py -v
```

Expected: PASS.

- [ ] **Step 6: Commit auth and settings**

```bash
git add backend
git commit -m "feat: add auth and settings api"
```

---

### Task 3: MoviePilot Parser and STRM Service

**Files:**
- Create: `backend/app/services/moviepilot_parser.py`
- Create: `backend/app/services/strm_service.py`
- Modify: `backend/tests/test_moviepilot_strm.py`

- [ ] **Step 1: Write parser and STRM tests first**

Create `backend/tests/test_moviepilot_strm.py`:

```python
from pathlib import Path

import pytest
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
```

Create `backend/tests/conftest.py` with isolated SQLite test storage and a reusable `session` fixture:

```python
from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.models.entities import Setting
from app.services.bootstrap import bootstrap_defaults


@pytest.fixture()
def test_engine(tmp_path: Path):
    db_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    with Session(engine) as seed_session:
        bootstrap_defaults(seed_session)
    return engine


@pytest.fixture()
def session(test_engine):
    with Session(test_engine) as session:
        yield session


@pytest.fixture(autouse=True)
def isolated_app_db(monkeypatch, test_engine):
    import app.db.session as db_session
    import app.api.routes as routes

    def override_session():
        with Session(test_engine) as session:
            yield session

    monkeypatch.setattr(db_session, "engine", test_engine)
    routes.get_session = override_session
```

If FastAPI dependency overrides are needed during implementation, add this to the fixture after importing `app.main.app`:

```python
from app.main import app
from app.db.session import get_session

app.dependency_overrides[get_session] = override_session
yield
app.dependency_overrides.clear()
```

Run:

```bash
cd /data/mpsyncstrm/backend
uv run pytest tests/test_moviepilot_strm.py -v
```

Expected: FAIL because services are not implemented.

- [ ] **Step 2: Implement MoviePilot parser**

Create `backend/app/services/moviepilot_parser.py`:

```python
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
```

- [ ] **Step 3: Implement STRM service**

Create `backend/app/services/strm_service.py` with safe path handling and template validation:

```python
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
```

- [ ] **Step 4: Run parser/STRM tests**

```bash
cd /data/mpsyncstrm/backend
uv run pytest tests/test_moviepilot_strm.py -v
```

Expected: PASS.

- [ ] **Step 5: Run all backend tests so far**

```bash
cd /data/mpsyncstrm/backend
uv run pytest -v
```

Expected: PASS.

- [ ] **Step 6: Commit parser and STRM service**

```bash
git add backend
git commit -m "feat: add moviepilot parsing and strm generation"
```

---

### Task 4: Webhook Ingest, Emby Refresh, and Telegram Notification

**Files:**
- Create: `backend/app/services/emby_service.py`
- Create: `backend/app/services/telegram_service.py`
- Modify: `backend/app/api/routes.py`
- Modify: `backend/app/schemas/api.py`
- Create: `backend/tests/test_webhook_flow.py`

- [ ] **Step 1: Write webhook flow tests first**

Create `backend/tests/test_webhook_flow.py`:

```python
from pathlib import Path

from fastapi.testclient import TestClient
from sqlmodel import select

from app.main import app
from app.models.entities import MediaItem, StrmJob, WebhookEvent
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
    async def fake_refresh(self, server_url, api_key, library_id=None):
        return {"ok": True, "message": "refreshed", "details": {}}

    async def fake_send(self, bot_token, chat_id, message, proxy_url=None):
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
```

Run:

```bash
cd /data/mpsyncstrm/backend
uv run pytest tests/test_webhook_flow.py -v
```

Expected: FAIL because webhook/listing endpoints and services are incomplete.

- [ ] **Step 2: Add response schemas for listings and webhook ingest**

Extend `backend/app/schemas/api.py` with models for dashboard, webhook events, media items, STRM files, cleanup/delete responses, and ingest response. Required fields for frontend tables:

```python
from datetime import datetime
from typing import Any

class WebhookIngestResponse(BaseModel):
    status: str
    id: int | None = None
    process_status: str | None = None
    message: str | None = None

class WebhookEventSummary(BaseModel):
    id: int
    received_at: datetime
    media_title: str | None
    input_path: str | None
    source_ip: str | None
    parse_status: str
    process_status: str | None = None
    error_message: str | None = None

class PaginatedWebhookEvents(BaseModel):
    items: list[WebhookEventSummary]
    total: int
    page: int
    page_size: int

class StrmFileResponse(BaseModel):
    id: int
    output_path: str
    source_path: str | None
    pickcode: str | None
    playback_url: str | None

class MediaItemSummary(BaseModel):
    id: int
    created_at: datetime
    title: str | None
    input_path: str
    output_path: str | None
    status: str
    strm_files: list[StrmFileResponse] = Field(default_factory=list)
    error_message: str | None = None
    pickcode: str | None = None
    filename: str | None = None
    media_type: str | None = None

class PaginatedMediaItems(BaseModel):
    items: list[MediaItemSummary]
    total: int
    page: int
    page_size: int

class BulkDeleteRequest(BaseModel):
    ids: list[int]

class DeleteResponse(BaseModel):
    deleted: int

class DashboardStats(BaseModel):
    webhook_today: int
    webhook_total: int
    strm_ready: int
    strm_failed: int
    recent_errors: list[WebhookEventSummary] = Field(default_factory=list)
    recent_media: list[MediaItemSummary] = Field(default_factory=list)
```

- [ ] **Step 3: Implement Emby and Telegram service wrappers**

Create `backend/app/services/emby_service.py`:

```python
import httpx


class EmbyClient:
    async def test(self, server_url: str, api_key: str) -> dict:
        if not server_url or not api_key:
            return {"ok": False, "message": "Emby server URL and API key are required", "details": {}}
        url = f"{server_url.rstrip('/')}/System/Info?api_key={api_key}"
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(url)
            return {"ok": response.is_success, "message": "Emby 连接成功" if response.is_success else f"Emby 连接失败: HTTP {response.status_code}", "details": {"status_code": response.status_code}}
        except Exception as exc:
            return {"ok": False, "message": f"Emby 连接失败: {exc}", "details": {}}

    async def refresh(self, server_url: str, api_key: str, library_id: str | None = None) -> dict:
        if not server_url or not api_key:
            return {"ok": False, "message": "Emby server URL and API key are required", "details": {}}
        path = f"/Items/{library_id}/Refresh" if library_id else "/Library/Refresh"
        url = f"{server_url.rstrip()}{path}?api_key={api_key}"
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.post(url)
            return {"ok": response.is_success, "message": "Emby 刷新已触发" if response.is_success else f"Emby 刷新失败: HTTP {response.status_code}", "details": {"status_code": response.status_code}}
        except Exception as exc:
            return {"ok": False, "message": f"Emby 刷新失败: {exc}", "details": {"url": url}}
```

Create `backend/app/services/telegram_service.py`:

```python
import httpx


class TelegramNotifier:
    async def test(self, bot_token: str, chat_id: str, proxy_url: str | None = None) -> dict:
        return await self.send(bot_token, chat_id, "MP Sync Strm 测试通知", proxy_url)

    async def send(self, bot_token: str, chat_id: str, message: str, proxy_url: str | None = None) -> dict:
        if not bot_token or not chat_id:
            return {"ok": False, "message": "Telegram bot token and chat id are required", "details": {}}
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        proxies = proxy_url if proxy_url else None
        try:
            async with httpx.AsyncClient(timeout=20, proxy=proxies) as client:
                response = await client.post(url, json={"chat_id": chat_id, "text": message})
            return {"ok": response.is_success, "message": "Telegram 发送成功" if response.is_success else f"Telegram 发送失败: HTTP {response.status_code}", "details": {"status_code": response.status_code}}
        except Exception as exc:
            return {"ok": False, "message": f"Telegram 发送失败: {exc}", "details": {}}
```

- [ ] **Step 4: Implement webhook ingest and listing endpoints**

Extend `backend/app/api/routes.py` to add:

- `POST /webhooks/moviepilot`
- `GET /webhook-events`
- `GET /media-items`
- `GET /dashboard`
- `POST /emby/test`
- `POST /telegram/test`

Add these imports to `backend/app/api/routes.py` for webhook ingestion and listing endpoints:

```python
import json
from datetime import datetime, time, timezone

from fastapi import Header, Query, Request
from sqlmodel import func

from app.models.entities import EmbyJob, MediaItem, NotificationLog, StrmFile, StrmJob, WebhookEvent
from app.schemas.api import (
    DashboardStats,
    MediaItemSummary,
    PaginatedMediaItems,
    PaginatedWebhookEvents,
    StrmFileResponse,
    TestResponse,
    WebhookEventSummary,
    WebhookIngestResponse,
)
from app.services.emby_service import EmbyClient
from app.services.moviepilot_parser import parse_moviepilot_payload
from app.services.settings_service import get_setting_value
from app.services.strm_service import create_strm_from_transfer
from app.services.telegram_service import TelegramNotifier
```

Use these helper shapes:

```python
def _json_dumps(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def _latest_strm_job(session: Session, media_item_id: int) -> StrmJob | None:
    return session.exec(select(StrmJob).where(StrmJob.media_item_id == media_item_id).order_by(StrmJob.created_at.desc())).first()
```

When ingesting transfer complete:

1. Validate token against `get_setting_value(session, "webhook.token")`.
2. Return `401` if token missing or invalid.
3. Return `{"status": "ignored"}` for non-transfer events before inserting rows.
4. Insert `WebhookEvent`.
5. Insert `MediaItem` with parsed fields.
6. Call `create_strm_from_transfer(session, media_item.id, parsed)`.
7. Update `MediaItem.status` from job status.
8. Update `WebhookEvent.process_status` and `error_message`.
9. If STRM ready, call Emby refresh when configured and record `EmbyJob`.
10. Call Telegram when configured and record `NotificationLog`.
11. Return `WebhookIngestResponse(status="processed", id=event.id, process_status=event.process_status)`.

For listing endpoints, use simple filtering:

```python
keyword: str | None = None
status_filter: str | None = Query(default=None, alias="status")
page: int = 1
page_size: int = 20
```

The media table response must populate these `MediaItemSummary` fields for every row:

```python
MediaItemSummary(
    id=item.id or 0,
    created_at=item.created_at,
    title=item.title,
    input_path=item.input_path,
    output_path=job.output_path if job else None,
    status=job.status if job else item.status,
    error_message=job.error_message if job else None,
    pickcode=item.pickcode,
    filename=item.filename,
    media_type=item.media_type,
    strm_files=strm_files,
)
```

- [ ] **Step 5: Run webhook tests**

```bash
cd /data/mpsyncstrm/backend
uv run pytest tests/test_webhook_flow.py -v
```

Expected: PASS.

- [ ] **Step 6: Run all backend tests**

```bash
cd /data/mpsyncstrm/backend
uv run pytest -v
```

Expected: PASS.

- [ ] **Step 7: Commit webhook flow**

```bash
git add backend
git commit -m "feat: add webhook ingest flow"
```

---

### Task 5: Log Deletion, Clear, Reparse, and Retention Cleanup

**Files:**
- Create: `backend/app/services/log_cleanup_service.py`
- Modify: `backend/app/api/routes.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_log_deletion_cleanup.py`

- [ ] **Step 1: Write deletion and cleanup tests first**

Create `backend/tests/test_log_deletion_cleanup.py` with tests that prove deletion decoupling and `.strm` preservation:

```python
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.main import app
from app.models.entities import MediaItem, StrmFile, StrmJob, WebhookEvent


def login(client: TestClient) -> str:
    return client.post("/api/auth/login", json={"username": "admin", "password": "admin"}).json()["access_token"]


def create_flow(client: TestClient, token: str, tmp_path: Path):
    client.put("/api/settings", headers={"Authorization": f"Bearer {token}"}, json={"settings": [
        {"key": "webhook.token", "value": "hook", "is_secret": True},
        {"key": "strm.base_url", "value": "http://play.example", "is_secret": False},
        {"key": "strm.output_dir", "value": str(tmp_path), "is_secret": False},
        {"key": "115.root_path", "value": "/emby", "is_secret": False},
    ]})
    payload = {"type": "transfer.complete", "data": {"mediainfo": {"title": "Replay"}, "transferinfo": {"target_item": {"path": "/emby/Movies/Replay/Replay.mkv", "name": "Replay.mkv", "basename": "Replay", "pickcode": "pc"}}}}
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
```

Append this retention test to `backend/tests/test_log_deletion_cleanup.py`:

```python
def test_retention_cleanup_removes_old_database_logs_without_deleting_strm(session: Session, tmp_path: Path):
    from app.models.entities import Setting
    from app.services.log_cleanup_service import cleanup_expired_logs

    old_time = datetime.now(timezone.utc) - timedelta(days=10)
    strm_path = tmp_path / "kept.strm"
    strm_path.write_text("playback", encoding="utf-8")

    setting = session.get(Setting, "logs.retention_days")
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
```

Run:

```bash
cd /data/mpsyncstrm/backend
uv run pytest tests/test_log_deletion_cleanup.py -v
```

Expected: FAIL because deletion endpoints and cleanup are not implemented.

- [ ] **Step 2: Implement log cleanup service**

Create `backend/app/services/log_cleanup_service.py`:

```python
from datetime import datetime, timedelta, timezone

from sqlmodel import Session, select

from app.models.entities import MediaItem, StrmFile, StrmJob, WebhookEvent
from app.services.settings_service import get_setting_value


def retention_days(session: Session) -> int:
    try:
        return int(get_setting_value(session, "logs.retention_days", "90"))
    except ValueError:
        return 90


def delete_webhook_events(session: Session, ids: list[int] | None = None, older_than: datetime | None = None) -> int:
    query = select(WebhookEvent)
    events = session.exec(query).all()
    count = 0
    id_set = set(ids or [])
    for event in events:
        if ids is not None and event.id not in id_set:
            continue
        if older_than is not None and event.received_at >= older_than:
            continue
        session.delete(event)
        count += 1
    session.commit()
    return count


def delete_media_items(session: Session, ids: list[int] | None = None, older_than: datetime | None = None) -> int:
    items = session.exec(select(MediaItem)).all()
    count = 0
    id_set = set(ids or [])
    for item in items:
        if ids is not None and item.id not in id_set:
            continue
        if older_than is not None and item.created_at >= older_than:
            continue
        jobs = session.exec(select(StrmJob).where(StrmJob.media_item_id == item.id)).all()
        for job in jobs:
            files = session.exec(select(StrmFile).where(StrmFile.strm_job_id == job.id)).all()
            for file in files:
                session.delete(file)
            session.delete(job)
        session.delete(item)
        count += 1
    session.commit()
    return count


def clear_webhook_events(session: Session) -> int:
    return delete_webhook_events(session)


def clear_media_items(session: Session) -> int:
    return delete_media_items(session)


def cleanup_expired_logs(session: Session) -> dict[str, int]:
    days = retention_days(session)
    if days <= 0:
        return {"deleted_webhook_events": 0, "deleted_media_items": 0}
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    return {
        "deleted_webhook_events": delete_webhook_events(session, older_than=cutoff),
        "deleted_media_items": delete_media_items(session, older_than=cutoff),
    }
```

- [ ] **Step 3: Add deletion, clear, and reparse endpoints**

Extend `backend/app/api/routes.py` with concrete deletion endpoints:

```python
from app.services.log_cleanup_service import (
    clear_media_items,
    clear_webhook_events,
    delete_media_items,
    delete_webhook_events,
)

@router.delete("/webhook-events/{event_id}", response_model=DeleteResponse)
def delete_webhook_event(
    event_id: int,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> DeleteResponse:
    return DeleteResponse(deleted=delete_webhook_events(session, [event_id]))


@router.post("/webhook-events/bulk-delete", response_model=DeleteResponse)
def bulk_delete_webhook_events(
    payload: BulkDeleteRequest,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> DeleteResponse:
    return DeleteResponse(deleted=delete_webhook_events(session, payload.ids))


@router.post("/webhook-events/clear", response_model=DeleteResponse)
def clear_webhook_logs(
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> DeleteResponse:
    return DeleteResponse(deleted=clear_webhook_events(session))


@router.delete("/media-items/{item_id}", response_model=DeleteResponse)
def delete_media_item(
    item_id: int,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> DeleteResponse:
    return DeleteResponse(deleted=delete_media_items(session, [item_id]))


@router.post("/media-items/bulk-delete", response_model=DeleteResponse)
def bulk_delete_media_items(
    payload: BulkDeleteRequest,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> DeleteResponse:
    return DeleteResponse(deleted=delete_media_items(session, payload.ids))


@router.post("/media-items/clear", response_model=DeleteResponse)
def clear_media_logs(
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> DeleteResponse:
    return DeleteResponse(deleted=clear_media_items(session))
```

For `POST /webhook-events/{id}/reparse`, load the event, parse `raw_body`, create a new or updated media record and STRM job from that raw body. If the event no longer exists, return 404.

- [ ] **Step 4: Run cleanup on startup and add daily loop**

Modify `backend/app/main.py` lifespan:

```python
import asyncio
from app.services.log_cleanup_service import cleanup_expired_logs

async def cleanup_loop() -> None:
    while True:
        await asyncio.sleep(24 * 60 * 60)
        with Session(engine) as session:
            cleanup_expired_logs(session)
```

During startup, run `cleanup_expired_logs(session)` after `bootstrap_defaults(session)`, then schedule `asyncio.create_task(cleanup_loop())` and cancel the task on shutdown.

- [ ] **Step 5: Run log deletion tests**

```bash
cd /data/mpsyncstrm/backend
uv run pytest tests/test_log_deletion_cleanup.py -v
```

Expected: PASS.

- [ ] **Step 6: Run complete backend suite**

```bash
cd /data/mpsyncstrm/backend
uv run pytest -v
```

Expected: PASS.

- [ ] **Step 7: Commit log deletion and cleanup**

```bash
git add backend
git commit -m "feat: add decoupled log cleanup"
```

---

### Task 6: Frontend Shell, API Client, Routing, and Layout

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/index.html`
- Create: `frontend/vite.config.js`
- Create: `frontend/src/main.js`
- Create: `frontend/src/App.vue`
- Create: `frontend/src/router/index.js`
- Create: `frontend/src/api/client.js`
- Create: `frontend/src/styles.css`
- Create: `frontend/src/views/Login.vue`
- Create: placeholder view files for all routes

- [ ] **Step 1: Create frontend manifest**

Create `frontend/package.json`:

```json
{
  "name": "mp-sync-strm-frontend",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite --host 0.0.0.0",
    "build": "vite build",
    "preview": "vite preview --host 0.0.0.0"
  },
  "dependencies": {
    "@vitejs/plugin-vue": "latest",
    "vite": "latest",
    "vue": "latest",
    "vue-router": "latest",
    "lucide-vue-next": "latest"
  },
  "devDependencies": {}
}
```

Run:

```bash
cd /data/mpsyncstrm/frontend
npm install
```

Expected: `package-lock.json` created.

- [ ] **Step 2: Add API client**

Create `frontend/src/api/client.js`:

```js
const TOKEN_KEY = 'mp_sync_strm_token'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY)
}

async function request(path, options = {}) {
  const headers = new Headers(options.headers || {})
  if (!headers.has('Content-Type') && options.body) headers.set('Content-Type', 'application/json')
  const token = getToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const response = await fetch(`/api${path}`, { ...options, headers })
  const text = await response.text()
  const data = text ? JSON.parse(text) : null
  if (!response.ok) {
    const message = data?.detail || data?.message || `HTTP ${response.status}`
    throw new Error(message)
  }
  return data
}

export const api = {
  login: (payload) => request('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  me: () => request('/auth/me'),
  updateProfile: (payload) => request('/auth/profile', { method: 'PUT', body: JSON.stringify(payload) }),
  updatePassword: (payload) => request('/auth/password', { method: 'PUT', body: JSON.stringify(payload) }),
  settings: () => request('/settings'),
  saveSettings: (settings) => request('/settings', { method: 'PUT', body: JSON.stringify({ settings }) }),
  dashboard: () => request('/dashboard'),
  webhookEvents: (params = {}) => request(`/webhook-events?${new URLSearchParams(params)}`),
  webhookEvent: (id) => request(`/webhook-events/${id}`),
  reparseWebhook: (id) => request(`/webhook-events/${id}/reparse`, { method: 'POST' }),
  deleteWebhook: (id) => request(`/webhook-events/${id}`, { method: 'DELETE' }),
  bulkDeleteWebhooks: (ids) => request('/webhook-events/bulk-delete', { method: 'POST', body: JSON.stringify({ ids }) }),
  clearWebhooks: () => request('/webhook-events/clear', { method: 'POST' }),
  mediaItems: (params = {}) => request(`/media-items?${new URLSearchParams(params)}`),
  deleteMedia: (id) => request(`/media-items/${id}`, { method: 'DELETE' }),
  bulkDeleteMedia: (ids) => request('/media-items/bulk-delete', { method: 'POST', body: JSON.stringify({ ids }) }),
  clearMedia: () => request('/media-items/clear', { method: 'POST' }),
  systemStatus: () => request('/system/status'),
  testEmby: () => request('/emby/test', { method: 'POST' }),
  testTelegram: () => request('/telegram/test', { method: 'POST' })
}
```

- [ ] **Step 3: Add router and route guard**

Create `frontend/src/router/index.js` with routes `/login`, `/`, `/media-items`, `/webhook-events`, `/settings`, `/system`. Use `getToken()` to redirect unauthenticated users to `/login`.

- [ ] **Step 4: Add left-nav app shell**

Create `frontend/src/App.vue` with a left navigation using lucide icons. Desktop shows fixed left nav; mobile uses a compact top bar. Navigation labels:

```text
仪表盘
入库记录
Webhook 日志
系统配置
系统状态
```

Create `frontend/src/styles.css` with restrained operational styling:

- 8px or smaller border radius.
- Stable table row heights.
- No hero page.
- No decorative gradients or orbs.
- Responsive table wrappers.
- Buttons with icons where meaningful.

- [ ] **Step 5: Add login page and placeholder views**

Create `frontend/src/views/Login.vue` with username/password form and default-friendly labels. Login calls `api.login`, stores token, then routes to `/`.

Create simple placeholder views for Dashboard, MediaRecords, WebhookLogs, Settings, and SystemStatus so routing can build.

- [ ] **Step 6: Run frontend build**

```bash
cd /data/mpsyncstrm/frontend
npm run build
```

Expected: PASS.

- [ ] **Step 7: Commit frontend shell**

```bash
git add frontend
git commit -m "feat: scaffold frontend admin shell"
```

---

### Task 7: Frontend Pages and Backend Detail Endpoints

**Files:**
- Modify: `backend/app/api/routes.py`
- Modify: `backend/app/schemas/api.py`
- Modify: `frontend/src/views/Dashboard.vue`
- Modify: `frontend/src/views/MediaRecords.vue`
- Modify: `frontend/src/views/WebhookLogs.vue`
- Modify: `frontend/src/views/Settings.vue`
- Modify: `frontend/src/views/SystemStatus.vue`
- Modify: `frontend/src/styles.css`

- [ ] **Step 1: Add detail endpoints required by pages**

Backend must expose these detail endpoints with concrete response shapes. Add these schemas to `backend/app/schemas/api.py`:

```python
class WebhookEventDetail(WebhookEventSummary):
    event_type: str | None = None
    headers: dict[str, object] = Field(default_factory=dict)
    raw_body: str
    parsed_payload: dict[str, object] = Field(default_factory=dict)
    linked_media_status: str | None = None


class MediaItemDetail(MediaItemSummary):
    webhook_event_id: int | None = None
    strm_job_id: int | None = None


class SystemStatusResponse(BaseModel):
    app_name: str
    version: str
    python_version: str
    database_path: str
    strm_output_dir: str
    secret_initialized: bool
    config_summary: dict[str, str] = Field(default_factory=dict)
```

Then implement:

```text
GET /api/webhook-events/{id}
GET /api/media-items/{id}
GET /api/system/status
```

`GET /api/system/status` must report `/data/db/app.db`, `/data/db/secret.key` existence, current `strm.output_dir`, and non-secret configuration summaries.

- [ ] **Step 2: Build Dashboard page**

`frontend/src/views/Dashboard.vue` calls `api.dashboard()` and renders compact stat tiles:

```text
今日 Webhook
总 Webhook
STRM 成功
STRM 失败
```

Also render recent media and recent errors in dense tables.

- [ ] **Step 3: Build Media Records page**

`frontend/src/views/MediaRecords.vue` main table columns must be exactly:

```text
创建时间
媒体标题
入库路径
输出路径
STRM 生成状态
```

Required controls:

- Keyword input.
- Status select with all/success/failure.
- Refresh icon button.
- Delete selected button disabled when nothing selected.
- Clear button text exactly `清空日志`.
- Confirmation before delete selected and clear.
- Expand row to show STRM files, pickcode, playback URL, STRM task ID, error message, original filename, and media type.

- [ ] **Step 4: Build Webhook Logs page**

`frontend/src/views/WebhookLogs.vue` main table columns must be exactly:

```text
接收时间
媒体标题
入库路径
来源 IP
解析状态
```

Required controls:

- Keyword input.
- Parse/process status select.
- Refresh icon button.
- Delete selected button disabled when nothing selected.
- Clear button text exactly `清空日志`.
- Confirmation before delete selected and clear.
- Detail panel for event type, headers, raw body, parsed snapshot, error message, linked media status.
- Reparse button in detail panel.

- [ ] **Step 5: Build Settings page**

`frontend/src/views/Settings.vue` groups settings:

```text
认证与 Webhook
STRM
115 路径映射
Emby
Telegram
日志策略
```

The Settings page must implement this state and behavior:

```js
const groups = [
  { name: '认证与 Webhook', keys: ['webhook.token'] },
  { name: 'STRM', keys: ['strm.base_url', 'strm.output_dir', 'strm.url_template'] },
  { name: '115 路径映射', keys: ['115.root_path'] },
  { name: 'Emby', keys: ['emby.server_url', 'emby.api_key', 'emby.library_id'] },
  { name: 'Telegram', keys: ['telegram.bot_token', 'telegram.chat_id', 'telegram.proxy_url'] },
  { name: '日志策略', keys: ['logs.retention_days'] }
]

function randomToken() {
  const bytes = new Uint8Array(24)
  crypto.getRandomValues(bytes)
  return Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('')
}
```

Required controls:

- Admin profile form calls `api.updateProfile({ username })`.
- Password form calls `api.updatePassword({ current_password, new_password })`.
- Webhook URL is `${window.location.origin}/api/webhooks/moviepilot?token=${webhookToken}`.
- Webhook token field has copy and regenerate icon buttons.
- `strm.base_url` label is marked required, but the save button still calls `api.saveSettings(settings)` when empty.
- Save settings via `/api/settings`.

- [ ] **Step 6: Build System Status page**

`frontend/src/views/SystemStatus.vue` renders system status and buttons for:

```text
测试 Emby
测试 Telegram
```

Do not add a manual STRM generation button.

- [ ] **Step 7: Run backend tests and frontend build**

```bash
cd /data/mpsyncstrm/backend
uv run pytest -v
cd /data/mpsyncstrm/frontend
npm run build
```

Expected: both PASS.

- [ ] **Step 8: Commit frontend pages**

```bash
git add backend frontend
git commit -m "feat: add admin pages"
```

---

### Task 8: Docker, Compose, README, and End-to-End Verification

**Files:**
- Create: `Dockerfile`
- Create: `docker-compose.yml`
- Create: `README.md`
- Modify: `backend/app/main.py` if static path needs adjustment

- [ ] **Step 1: Create Dockerfile**

Create root `Dockerfile` using multi-stage build:

```dockerfile
FROM node:24-alpine AS frontend-build
WORKDIR /src/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim AS runtime
WORKDIR /app
ENV PYTHONUNBUFFERED=1
ENV MP_SYNC_STATIC_DIR=/app/static
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev
COPY backend/app ./app
COPY --from=frontend-build /src/frontend/dist ./static
EXPOSE 8000
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

This Dockerfile assumes Task 1 has generated and committed `backend/uv.lock`. If `backend/uv.lock` is missing during Task 8, run `cd backend && uv sync`, commit the lockfile, and rerun `docker compose build`.

- [ ] **Step 2: Create docker compose file**

Create root `docker-compose.yml`:

```yaml
services:
  mp-sync-strm:
    build: .
    container_name: mp-sync-strm
    restart: unless-stopped
    ports:
      - "8000:8000"
    volumes:
      - ./data:/data
```

- [ ] **Step 3: Create README**

Create `README.md` with:

- Project purpose.
- Single-port deployment model.
- Default login `admin/admin` and instruction to change it in the backend UI.
- Data paths `/data/db/app.db`, `/data/db/secret.key`, `/data/strm`.
- MoviePilot webhook URL format.
- STRM template default.
- Statement that playback proxy, 115 login, and 115 directory enumeration are not implemented.
- Docker commands.
- Local backend commands using uv.
- Local frontend commands using npm.

- [ ] **Step 4: Run full local verification**

```bash
cd /data/mpsyncstrm/backend
uv run pytest -v
cd /data/mpsyncstrm/frontend
npm run build
cd /data/mpsyncstrm
docker compose build
```

Expected: all commands PASS.

- [ ] **Step 5: Optionally smoke-test the container**

Run:

```bash
cd /data/mpsyncstrm
docker compose up -d
curl -fsS http://localhost:8000/api/health
docker compose down
```

Expected: health returns `{"status":"ok"}` and compose stops cleanly.

- [ ] **Step 6: Commit deployment and docs**

```bash
git add Dockerfile docker-compose.yml README.md backend frontend
git commit -m "chore: add docker deployment"
```

---

## Final Verification Before Completion

Run all verification commands from the repo root:

```bash
cd /data/mpsyncstrm/backend
uv run pytest -v
cd /data/mpsyncstrm/frontend
npm run build
cd /data/mpsyncstrm
docker compose build
```

If Docker is available and port 8000 is free, also run:

```bash
docker compose up -d
curl -fsS http://localhost:8000/api/health
docker compose down
```

Expected final state:

- Backend tests pass.
- Frontend build passes.
- Docker image builds.
- One service exposes `8000:8000`.
- `/data` is the only required runtime volume.
- Default login is `admin/admin`.
- SQLite path is `/data/db/app.db`.
- JWT secret persists at `/data/db/secret.key`.
- Deleting webhook logs does not delete media logs.
- Deleting media logs does not delete webhook logs.
- No log deletion removes generated `.strm` files.
- Future STRM generation depends only on current webhook payload and current configuration.
