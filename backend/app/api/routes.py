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
