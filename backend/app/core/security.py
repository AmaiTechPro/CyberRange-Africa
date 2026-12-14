from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.db.session import get_db
from app.models.domain import User, UserRole

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(
    subject: str,
    role: str,
    session_version: int = 1,
    expires_delta: Optional[timedelta] = None,
) -> str:
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode = {
        "sub": str(subject),
        "role": role,
        "sv": int(session_version or 1),
        "exp": expire,
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise credentials_exception

    # Single active session enforcement for non-admin accounts
    if user.role != UserRole.ADMIN:
        token_sv = payload.get("sv")
        db_sv = int(getattr(user, "session_version", 1) or 1)
        if token_sv is None or int(token_sv) != db_sv:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session expired because your account was signed in on another device.",
                headers={"WWW-Authenticate": "Bearer"},
            )

    return user


async def get_optional_current_user(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str = payload.get("sub")
        if not user_id:
            return None
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user is None or not user.is_active:
            return None
        if user.role != UserRole.ADMIN:
            token_sv = payload.get("sv")
            db_sv = int(getattr(user, "session_version", 1) or 1)
            if token_sv is None or int(token_sv) != db_sv:
                return None
        return user
    except Exception:
        return None


class RoleChecker:
    def __init__(self, allowed_roles: List[UserRole], require_approved_instructor: bool = False):
        self.allowed_roles = allowed_roles
        self.require_approved_instructor = require_approved_instructor

    def __call__(self, user: User = Depends(get_current_user)) -> User:
        if user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operation requires one of roles: {[r.value for r in self.allowed_roles]}",
            )
        if self.require_approved_instructor and user.role == UserRole.INSTRUCTOR:
            if getattr(user, "instructor_status", "none") != "approved":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Instructor account is pending Administrator verification.",
                )
        return user


require_student = RoleChecker([UserRole.STUDENT, UserRole.INSTRUCTOR, UserRole.ADMIN])
require_instructor = RoleChecker([UserRole.INSTRUCTOR, UserRole.ADMIN], require_approved_instructor=True)
require_admin = RoleChecker([UserRole.ADMIN])
