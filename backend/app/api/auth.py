"""Authentication endpoints (login, registration, current user)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import ConflictError
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models.enums import UserRole
from app.models.representative import Representative
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.common import ErrorResponse
from app.schemas.user import UserRead
from app.services.common import record_audit_log

router = APIRouter(prefix="/auth", tags=["auth"])


def _ensure_representative_profile(db: Session, user: User) -> None:
    """Backfill the profile for representative accounts created by older builds."""
    if user.role == UserRole.REPRESENTATIVE and user.representative is None:
        db.add(Representative(user_id=user.id))
        db.flush()


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={401: {"model": ErrorResponse}},
    summary="Authenticate with email and password to receive an HS256 JWT",
)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if user is None or not user.is_active or not verify_password(payload.password, user.hashed_password):
        record_audit_log(
            db,
            action="auth.login_failed",
            entity_type="user",
            entity_id=user.id if user else None,
            user_id=user.id if user else None,
            new_values={"email": normalized_email},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    _ensure_representative_profile(db, user)
    record_audit_log(
        db,
        action="auth.login_success",
        entity_type="user",
        entity_id=user.id,
        user_id=user.id,
        new_values={"email": user.email, "role": user.role.value},
    )
    db.commit()

    token = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserRead.model_validate(user),
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    responses={403: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
    summary="Register a new user account",
)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    if payload.role != UserRole.REPRESENTATIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Manager and admin accounts must be created or promoted by an administrator.",
        )

    normalized_email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing is not None:
        raise ConflictError("An account with this email already exists.")

    user = User(
        email=normalized_email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    # Public registration creates a usable representative account.  Without
    # this profile, representative-scoped lead queries have no representative
    # id and therefore return an empty queue forever.
    _ensure_representative_profile(db, user)
    record_audit_log(
        db,
        action="auth.register",
        entity_type="user",
        entity_id=user.id,
        user_id=user.id,
        new_values={"email": user.email, "role": user.role.value},
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserRead.model_validate(user),
    )


@router.get(
    "/me",
    response_model=UserRead,
    responses={401: {"model": ErrorResponse}},
    summary="Return the currently authenticated user profile",
)
def get_me(current_user: User = Depends(get_current_user)) -> UserRead:
    return UserRead.model_validate(current_user)
