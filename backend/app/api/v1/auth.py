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

    token = create_access_token(subject=str(user.id), role=user.role.value)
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
