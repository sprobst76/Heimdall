from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    # Optional: the web frontend relies on the httpOnly refresh_token cookie
    # instead (it can't read the cookie value to put it here). Bearer clients
    # (Flutter, native agents) still send it explicitly.
    refresh_token: str | None = None


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    name: str
    family_name: str  # creates new family on first registration


class RegisterWithInvitationRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    password_confirm: str = Field(min_length=8)
    name: str
    invitation_code: str


class PinLoginRequest(BaseModel):
    child_name: str
    family_name: str
    pin: str = Field(pattern=r"^\d{4,8}$")


class ProfileUpdate(BaseModel):
    name: str | None = None
    email: EmailStr | None = None


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)
    new_password_confirm: str = Field(min_length=8)
