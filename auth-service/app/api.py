import logging
import smtplib
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.email import MailConfigurationError, send_password_reset_email
from app.models import PasswordResetToken, RefreshSession, User
from app.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)
from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    hash_token,
    new_opaque_token,
    verify_password,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])
bearer = HTTPBearer(auto_error=False)
REFRESH_COOKIE_NAME = "datamind_refresh"
REFRESH_COOKIE_PATH = "/api/v1/auth"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _is_expired(expires_at: datetime, now: datetime) -> bool:
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at <= now


def _set_refresh_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        max_age=settings.refresh_token_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.refresh_cookie_secure,
        samesite=settings.refresh_cookie_samesite,
        path=REFRESH_COOKIE_PATH,
    )


def _clear_refresh_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.refresh_cookie_secure,
        samesite=settings.refresh_cookie_samesite,
    )


def _create_refresh_session(
    db: Session, user: User, settings: Settings
) -> str:
    raw_token = new_opaque_token()
    now = _utcnow()
    db.add(
        RefreshSession(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            created_at=now,
            expires_at=now + timedelta(days=settings.refresh_token_days),
        )
    )
    return raw_token


def _token_response(user: User, settings: Settings) -> TokenResponse:
    access_token, expires_in = create_access_token(user.id, settings)
    return TokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email or password.",
        headers={"WWW-Authenticate": "Bearer"},
    )


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(
    request: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    user = User(
        full_name=request.full_name,
        email=str(request.email).lower(),
        password_hash=hash_password(request.password),
        created_at=_utcnow(),
    )
    db.add(user)
    try:
        db.flush()
        refresh_token = _create_refresh_session(db, user, settings)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=409, detail="An account with this email already exists."
        ) from error

    _set_refresh_cookie(response, refresh_token, settings)
    return _token_response(user, settings)


@router.post("/login", response_model=TokenResponse)
def login(
    request: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    user = db.scalar(
        select(User).where(User.email == str(request.email).lower())
    )
    if user is None or not verify_password(request.password, user.password_hash):
        raise _unauthorized()

    refresh_token = _create_refresh_session(db, user, settings)
    db.commit()
    _set_refresh_cookie(response, refresh_token, settings)
    return _token_response(user, settings)


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    raw_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if not raw_token:
        _clear_refresh_cookie(response, settings)
        raise HTTPException(status_code=401, detail="Refresh session is invalid or expired.")

    session = db.scalar(
        select(RefreshSession)
        .where(RefreshSession.token_hash == hash_token(raw_token))
        .with_for_update()
    )
    now = _utcnow()
    if (
        session is None
        or session.revoked_at is not None
        or _is_expired(session.expires_at, now)
    ):
        _clear_refresh_cookie(response, settings)
        raise HTTPException(status_code=401, detail="Refresh session is invalid or expired.")

    user = db.get(User, session.user_id)
    if user is None:
        session.revoked_at = now
        db.commit()
        _clear_refresh_cookie(response, settings)
        raise HTTPException(status_code=401, detail="Refresh session is invalid or expired.")

    session.revoked_at = now
    next_refresh_token = _create_refresh_session(db, user, settings)
    db.commit()
    _set_refresh_cookie(response, next_refresh_token, settings)
    return _token_response(user, settings)


@router.post("/logout", status_code=204)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    raw_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if raw_token:
        session = db.scalar(
            select(RefreshSession).where(
                RefreshSession.token_hash == hash_token(raw_token),
                RefreshSession.revoked_at.is_(None),
            )
        )
        if session is not None:
            session.revoked_at = _utcnow()
            db.commit()
    _clear_refresh_cookie(response, settings)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        user_id = decode_access_token(credentials.credentials, settings)
    except jwt.InvalidTokenError as error:
        raise HTTPException(
            status_code=401,
            detail="Access token is invalid or expired.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Account no longer exists.")
    return user


@router.get("/me", response_model=UserResponse)
def get_me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(user)


@router.post("/forgot-password", status_code=202)
def forgot_password(
    request: ForgotPasswordRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    if not settings.smtp_host or not settings.smtp_from:
        raise HTTPException(
            status_code=503,
            detail="Password recovery is not configured. Contact your administrator.",
        )

    user = db.scalar(
        select(User).where(User.email == str(request.email).lower())
    )
    if user is not None:
        raw_token = new_opaque_token()
        now = _utcnow()
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                created_at=now,
                expires_at=now + timedelta(minutes=settings.password_reset_minutes),
            )
        )
        db.commit()
        reset_url = (
            f"{settings.frontend_base_url.rstrip('/')}/reset-password"
            f"?token={quote(raw_token)}"
        )
        try:
            send_password_reset_email(user.email, reset_url, settings)
        except (MailConfigurationError, OSError, smtplib.SMTPException) as error:
            logger.error("Unable to send password reset email: %s", error)
            raise HTTPException(
                status_code=503, detail="Unable to send password recovery email."
            ) from error

    return {"message": "If the account exists, password reset instructions have been sent."}


@router.post("/reset-password", status_code=204)
def reset_password(
    request: ResetPasswordRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> Response:
    reset_token = db.scalar(
        select(PasswordResetToken)
        .where(PasswordResetToken.token_hash == hash_token(request.token))
        .with_for_update()
    )
    now = _utcnow()
    if (
        reset_token is None
        or reset_token.used_at is not None
        or _is_expired(reset_token.expires_at, now)
    ):
        raise HTTPException(status_code=400, detail="Password reset link is invalid or expired.")

    user = db.get(User, reset_token.user_id)
    if user is None:
        raise HTTPException(status_code=400, detail="Password reset link is invalid or expired.")

    user.password_hash = hash_password(request.new_password)
    for token in user.password_reset_tokens:
        token.used_at = now
    for session in user.refresh_sessions:
        session.revoked_at = now
    db.commit()
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
