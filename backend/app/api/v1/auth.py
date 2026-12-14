import asyncio
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.rate_limit import rate_limiter
from app.core.security import create_access_token, get_current_user, get_password_hash, verify_password
from app.db.session import get_db
from app.models.domain import AccountActionToken, AuditLog, Certificate, User, UserRole
from app.schemas.schemas import Token, UserCreate, UserOut
from app.services.mailer import send_password_reset_email, send_verification_email

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


async def issue_account_action_token(
    db: AsyncSession,
    user: User,
    purpose: str,
    ttl_minutes: int,
) -> str:
    now = datetime.utcnow()
    await db.execute(
        update(AccountActionToken)
        .where(
            AccountActionToken.user_id == user.id,
            AccountActionToken.purpose == purpose,
            AccountActionToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    raw_token = secrets.token_urlsafe(32)
    db.add(
        AccountActionToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=_hash_token(raw_token),
            expires_at=now + timedelta(minutes=ttl_minutes),
        )
    )
    await db.flush()
    return raw_token


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, request: Request, db: AsyncSession = Depends(get_db)):
    await rate_limiter(request, limit=10, window_seconds=60)
    clean_email = user_in.email.strip().lower()
    existing = await db.execute(select(User).where(User.email == clean_email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    wants_instructor = user_in.role == UserRole.INSTRUCTOR
    assigned_role = UserRole.STUDENT
    instructor_status = "pending" if wants_instructor else "none"

    user = User(
        email=clean_email,
        full_name=user_in.full_name.strip(),
        hashed_password=get_password_hash(user_in.password),
        role=assigned_role,
        country=user_in.country,
        email_verified=False,
        instructor_status=instructor_status,
        instructor_bio=(user_in.instructor_bio or "").strip() or None,
        requested_tracks=list(dict.fromkeys(user_in.requested_tracks or [])) if wants_instructor else [],
    )
    db.add(user)
    await db.flush()

    raw_verify_token = await issue_account_action_token(db, user, "verify_email", ttl_minutes=24 * 60)

    db.add(
        AuditLog(
            user_id=user.id,
            action="INSTRUCTOR_APPLICATION_SUBMITTED" if wants_instructor else "USER_REGISTERED",
            resource=f"user:{user.email}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    await db.refresh(user)

    verify_url = f"{settings.FRONTEND_PUBLIC_URL.rstrip('/')}/verify-email?token={raw_verify_token}"
    asyncio.create_task(send_verification_email(user.email, user.full_name, verify_url, is_reissue=False))

    return user


@router.post("/login", response_model=Token)
async def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    await rate_limiter(request, limit=15, window_seconds=60)
    clean_email = form_data.username.strip().lower()
    result = await db.execute(select(User).where(User.email == clean_email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account suspended. Contact platform administration.")

    if getattr(user, "instructor_status", "none") == "pending":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your Instructor application is pending Platform Administrator approval. Sign-in will activate once approved.",
        )
    if getattr(user, "instructor_status", "none") == "rejected":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your Instructor access has been declined or suspended by the Platform Administrator.",
        )

    user.session_version = int(getattr(user, "session_version", 1) or 1) + 1
    token = create_access_token(
        subject=str(user.id),
        role=user.role.value,
        session_version=user.session_version,
    )
    db.add(
        AuditLog(
            user_id=user.id,
            action="USER_LOGIN",
            resource=f"user:{user.email}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return Token(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
async def get_profile(current_user: User = Depends(get_current_user)):
    return current_user


class ProfileUpdateIn(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    country: Optional[str] = Field(default=None, min_length=2, max_length=80)
    instructor_bio: Optional[str] = Field(default=None, max_length=1000)
    current_password: Optional[str] = None
    new_password: Optional[str] = Field(default=None, min_length=8, max_length=128)


@router.patch("/me", response_model=UserOut)
async def update_profile(
    payload: ProfileUpdateIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    changed = False
    if payload.full_name is not None:
        clean_name = payload.full_name.strip()
        if len(clean_name) < 2:
            raise HTTPException(status_code=400, detail="Full name must be at least 2 characters")
        if clean_name != current_user.full_name:
            current_user.full_name = clean_name
            await db.execute(
                update(Certificate)
                .where(Certificate.user_id == current_user.id)
                .values(recipient_name=clean_name)
            )
            changed = True

    if payload.country is not None:
        clean_country = payload.country.strip()
        if clean_country and clean_country != current_user.country:
            current_user.country = clean_country
            changed = True

    if payload.instructor_bio is not None:
        current_user.instructor_bio = payload.instructor_bio.strip() or None
        changed = True

    if payload.new_password:
        if not payload.current_password or not verify_password(payload.current_password, current_user.hashed_password):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        current_user.hashed_password = get_password_hash(payload.new_password)
        changed = True

    if changed:
        db.add(
            AuditLog(
                user_id=current_user.id,
                action="USER_PROFILE_UPDATED",
                resource=f"user:{current_user.email}",
                ip_address=request.client.host if request.client else None,
            )
        )
        await db.commit()
        await db.refresh(current_user)

    return current_user


class TokenSubmitPayload(BaseModel):
    token: str = Field(..., min_length=10, max_length=256)


class ForgotPasswordPayload(BaseModel):
    email: EmailStr


class ResetPasswordPayload(BaseModel):
    token: str = Field(..., min_length=10, max_length=256)
    new_password: str = Field(..., min_length=8, max_length=128)


@router.post("/resend-verification")
async def resend_verification_email(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await rate_limiter(request, limit=5, window_seconds=300)
    if getattr(current_user, "email_verified", False):
        return {"status": "already_verified", "message": "Your email address is already verified."}

    raw_token = await issue_account_action_token(db, current_user, "verify_email", ttl_minutes=24 * 60)
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="EMAIL_VERIFICATION_SENT",
            resource=f"user:{current_user.email}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()

    verify_url = f"{settings.FRONTEND_PUBLIC_URL.rstrip('/')}/verify-email?token={raw_token}"
    sent = await send_verification_email(current_user.email, current_user.full_name, verify_url, is_reissue=True)
    if not sent:
        raise HTTPException(
            status_code=503,
            detail="Email delivery is currently unavailable. Please contact the platform administrator.",
        )

    return {
        "status": "sent",
        "message": f"Verification link sent to {current_user.email}. Check your inbox or spam folder.",
    }


@router.post("/verify-email")
async def confirm_email_verification(
    payload: TokenSubmitPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    await rate_limiter(request, limit=15, window_seconds=60)
    now = datetime.utcnow()
    token_hash = _hash_token(payload.token.strip())
    record = (
        await db.execute(
            select(AccountActionToken).where(
                AccountActionToken.token_hash == token_hash,
                AccountActionToken.purpose == "verify_email",
            )
        )
    ).scalar_one_or_none()

    if not record or record.used_at is not None or record.expires_at <= now:
        raise HTTPException(
            status_code=400,
            detail="This verification link is invalid or has expired. Please request a fresh link.",
        )

    user = (await db.execute(select(User).where(User.id == record.user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Account not found.")

    record.used_at = now
    user.email_verified = True
    user.email_verified_at = now

    db.add(
        AuditLog(
            user_id=user.id,
            action="EMAIL_VERIFIED",
            resource=f"user:{user.email}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {
        "status": "verified",
        "email": user.email,
        "message": "Your email address is verified. Official certificates and self-service password reset are now unlocked.",
    }


@router.post("/forgot-password")
async def request_password_reset(
    payload: ForgotPasswordPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    await rate_limiter(request, limit=5, window_seconds=600)
    clean_email = payload.email.strip().lower()
    user = (await db.execute(select(User).where(User.email == clean_email))).scalar_one_or_none()

    generic_msg = (
        "If an account with a verified email matches that address, a password reset link has been sent."
    )

    if not user or not user.is_active:
        return {"status": "ok", "message": generic_msg}

    if not getattr(user, "email_verified", False):
        db.add(
            AuditLog(
                user_id=user.id,
                action="PASSWORD_RESET_BLOCKED_UNVERIFIED",
                resource=f"user:{user.email}",
                ip_address=request.client.host if request.client else None,
            )
        )
        await db.commit()
        return {"status": "ok", "message": generic_msg}

    raw_token = await issue_account_action_token(db, user, "reset_password", ttl_minutes=30)
    db.add(
        AuditLog(
            user_id=user.id,
            action="PASSWORD_RESET_REQUESTED",
            resource=f"user:{user.email}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()

    reset_url = f"{settings.FRONTEND_PUBLIC_URL.rstrip('/')}/reset-password?token={raw_token}"
    await send_password_reset_email(user.email, user.full_name, reset_url)
    return {"status": "ok", "message": generic_msg}


@router.post("/reset-password")
async def complete_password_reset(
    payload: ResetPasswordPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    await rate_limiter(request, limit=10, window_seconds=300)
    now = datetime.utcnow()
    token_hash = _hash_token(payload.token.strip())
    record = (
        await db.execute(
            select(AccountActionToken).where(
                AccountActionToken.token_hash == token_hash,
                AccountActionToken.purpose == "reset_password",
            )
        )
    ).scalar_one_or_none()

    if not record or record.used_at is not None or record.expires_at <= now:
        raise HTTPException(
            status_code=400,
            detail="This password reset link is invalid or has expired. Please request a new reset link.",
        )

    user = (await db.execute(select(User).where(User.id == record.user_id))).scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=404, detail="Account not found.")

    if not getattr(user, "email_verified", False):
        raise HTTPException(
            status_code=403,
            detail="Password reset is restricted to verified email addresses.",
        )

    record.used_at = now
    user.hashed_password = get_password_hash(payload.new_password)
    user.session_version = int(getattr(user, "session_version", 1) or 1) + 1

    db.add(
        AuditLog(
            user_id=user.id,
            action="PASSWORD_RESET_COMPLETED",
            resource=f"user:{user.email}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {
        "status": "reset",
        "message": "Your password has been updated. Please sign in with your new password.",
    }
