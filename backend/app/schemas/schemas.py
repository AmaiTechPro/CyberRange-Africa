from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime
from app.models.domain import UserRole, LabCategory, SessionStatus

class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8)
    country: str = "Global"
    role: UserRole = UserRole.STUDENT
    instructor_bio: Optional[str] = None
    requested_tracks: List[str] = []

class UserOut(BaseModel):
    id: UUID
    email: EmailStr
    full_name: str
    role: UserRole
    country: str
    xp_points: int
    is_active: bool
    email_verified: bool = False
    instructor_status: str = "none"
    instructor_bio: Optional[str] = None
    requested_tracks: List[str] = []

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class LabTemplateCreate(BaseModel):
    slug: str
    title: str
    description: str
    category: LabCategory
    difficulty: str = "Intermediate"
    docker_image: str
    topology_spec: Dict[str, Any] = {}
    instructions_md: str
    grading_rubric: List[Dict[str, Any]]
    ttl_minutes: int = 60
    max_points: int = 100
    network_isolated: bool = True

class LabTemplateOut(BaseModel):
    id: UUID
    slug: str
    title: str
    description: str
    category: LabCategory
    difficulty: str
    ttl_minutes: int
    max_points: int
    instructions_md: str
    topology_spec: Dict[str, Any] = {}

    class Config:
        from_attributes = True

class LabSessionOut(BaseModel):
    id: UUID
    template_id: UUID
    status: SessionStatus
    score: int
    grading_details: Optional[Dict[str, Any]]
    started_at: datetime
    expires_at: datetime

    class Config:
        from_attributes = True
class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    country: Optional[str] = Field(None, min_length=2, max_length=100)
    current_password: Optional[str] = None
    new_password: Optional[str] = Field(None, min_length=8)
