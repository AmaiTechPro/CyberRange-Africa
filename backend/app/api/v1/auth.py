from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.models.domain import User, UserRole, AuditLog
from app.schemas.schemas import UserCreate, UserOut, Token
from app.core.security import get_password_hash, verify_password, create_access_token, get_current_user
from app.core.rate_limit import rate_limiter

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, request: Request, db: AsyncSession = Depends(get_db)):
    await rate_limiter(request, limit=10, window_seconds=60)
    existing = await db.execute(select(User).where(User.email == user_in.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    wants_instructor = user_in.role == UserRole.INSTRUCTOR
    # Never grant immediate instructor privileges on public signup; require admin vetting
    assigned_role = UserRole.STUDENT
    instructor_status = "pending" if wants_instructor else "none"

    user = User(
        email=user_in.email,
        full_name=user_in.full_name,
        hashed_password=get_password_hash(user_in.password),
        role=assigned_role,
        country=user_in.country,
        instructor_status=instructor_status,
        instructor_bio=(user_in.instructor_bio or "").strip() or None,
        requested_tracks=list(dict.fromkeys(user_in.requested_tracks or [])) if wants_instructor else [],
    )
    db.add(user)
    await db.flush()

    db.add(AuditLog(
        user_id=user.id,
        action="INSTRUCTOR_APPLICATION_SUBMITTED" if wants_instructor else "USER_REGISTERED",
        resource=f"user:{user.email}",
        ip_address=request.client.host if request.client else None
    ))
    await db.commit()
    await db.refresh(user)
    return user

@router.post("/login", response_model=Token)
async def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    await rate_limiter(request, limit=15, window_seconds=60)
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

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
    db.add(AuditLog(
        user_id=user.id,
        action="USER_LOGIN",
        resource=f"user:{user.email}",
        ip_address=request.client.host if request.client else None
    ))
    await db.commit()
    return Token(access_token=token, user=UserOut.model_validate(user))

@router.get("/me", response_model=UserOut)
async def get_profile(current_user: User = Depends(get_current_user)):
    return current_user

from typing import Optional
from pydantic import BaseModel, Field
from sqlalchemy import update
from app.models.domain import Certificate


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
