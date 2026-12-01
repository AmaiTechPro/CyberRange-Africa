# backend/app/api/v1/admin.py
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.db.session import get_db
from app.models.domain import User, UserRole, LabSession, SessionStatus, AuditLog
from app.core.security import require_admin

router = APIRouter(prefix="/admin", tags=["Admin"])

@router.get("/overview")
async def admin_overview(db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)):
    running_containers = (await db.execute(
        select(func.count(LabSession.id)).where(LabSession.status == SessionStatus.RUNNING)
    )).scalar()
    users = (await db.execute(select(User).order_by(User.created_at.desc()).limit(50))).scalars().all()
    logs = (await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(50))).scalars().all()

    return {
        "running_containers": running_containers,
        "users": [
            {"id": str(u.id), "email": u.email, "full_name": u.full_name, "role": u.role.value, "is_active": u.is_active}
            for u in users
        ],
        "audit_logs": [
            {"id": str(l.id), "action": l.action, "resource": l.resource, "ip": l.ip_address, "at": l.created_at}
            for l in logs
        ]
    }

@router.patch("/users/{user_id}/role")
async def update_user_role(user_id: UUID, role: UserRole, db: AsyncSession = Depends(get_db), _: User = Depends(require_admin)):
    res = await db.execute(select(User).where(User.id == user_id))
    target = res.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    target.role = role
    await db.commit()
    return {"status": "updated", "role": target.role.value}