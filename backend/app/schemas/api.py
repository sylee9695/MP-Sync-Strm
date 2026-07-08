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
