"""Authentication schemas."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field

from app.models.enums import UserRole
from app.schemas.user import UserRead


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    # Public registration can create a regular user/representative account.
    # Privileged roles are accepted by the schema so the client can present a
    # consistent account-type selector, but are rejected by the endpoint unless
    # they are provisioned by an administrator through the user-management API.
    role: UserRole = UserRole.REPRESENTATIVE


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserRead
